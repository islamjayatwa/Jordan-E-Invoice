"""
Jordan eFatoora — Invoice handler.

Called from doc_events hooks. Orchestrates the full e-invoice lifecycle:
  1. Generate UBL XML
  2. Sign XML (XAdES-BES)
  3. Generate QR code
  4. Submit to ISTD API
  5. Update invoice fields and eInvoice log
"""

import uuid as _uuid
from datetime import datetime, timezone

import frappe
from frappe import _
from frappe.utils import now_datetime


def on_sales_invoice_submit(doc, method=None):
    """Triggered when a Sales Invoice is submitted."""
    settings = _get_settings()
    if not settings or not settings.auto_submit_on_invoice_submit:
        return
    if doc.is_return and doc.jordan_invoice_type not in ("Credit Note", "Debit Note"):
        doc.jordan_invoice_type = "Credit Note"
    submit_einvoice(doc)


def on_sales_invoice_cancel(doc, method=None):
    """Triggered when a Sales Invoice is cancelled."""
    if not doc.jordan_einvoice_uuid:
        return
    cancel_einvoice(doc)


def on_pos_invoice_submit(doc, method=None):
    """Triggered when a POS Invoice is submitted."""
    settings = _get_settings()
    if not settings or not settings.submit_simplified_invoice:
        return
    if not doc.jordan_invoice_type:
        doc.jordan_invoice_type = "Simplified Tax Invoice"
    submit_einvoice(doc)


def on_pos_invoice_cancel(doc, method=None):
    """Triggered when a POS Invoice is cancelled."""
    if not doc.jordan_einvoice_uuid:
        return
    cancel_einvoice(doc)


def submit_einvoice(doc, retry: bool = False):
    """
    Full e-invoice submission pipeline.

    Args:
        doc: Sales Invoice or POS Invoice document
        retry: If True, this is a retry of a previously failed submission
    """
    settings = _get_settings()
    if not settings:
        frappe.log_error(
            title="Jordan eFatoora",
            message="Jordan eInvoice Settings not found. Cannot submit eInvoice.",
        )
        return

    # Generate or reuse UUID
    inv_uuid = getattr(doc, "jordan_einvoice_uuid", None) or str(_uuid.uuid4())

    # Create or update eInvoice Log
    log_doc = _get_or_create_log(doc, inv_uuid, retry)

    try:
        # 1. Generate UBL XML
        from jordan_einvoice.utils.xml_generator import JordanUBLInvoiceGenerator

        generator = JordanUBLInvoiceGenerator(doc, settings, inv_uuid)
        xml_bytes = generator.generate()

        log_doc.xml_content = xml_bytes.decode("utf-8")
        log_doc.save(ignore_permissions=True)

        # 2. Sign XML
        signed_xml_bytes = xml_bytes  # default: unsigned
        if settings.certificate and settings.private_key:
            from jordan_einvoice.utils.digital_signature import sign_invoice_xml

            signed_xml_bytes = sign_invoice_xml(
                xml_bytes=xml_bytes,
                private_key_pem=settings.get_password("private_key"),
                certificate_pem=settings.certificate,
            )
            log_doc.signed_xml_content = signed_xml_bytes.decode("utf-8")
            log_doc.save(ignore_permissions=True)

        # 3. Generate QR code
        from jordan_einvoice.utils.qr_code import build_qr_tlv, save_qr_code_to_file
        import hashlib, base64

        inv_hash = base64.b64encode(hashlib.sha256(signed_xml_bytes).digest()).decode()
        posting_dt = frappe.utils.get_datetime(doc.posting_date)
        invoice_datetime = posting_dt.strftime("%Y-%m-%dT%H:%M:%SZ")
        tax_amount = str(doc.total_taxes_and_charges or 0)
        grand_total = str(doc.grand_total or 0)

        qr_data = build_qr_tlv(
            seller_name=frappe.defaults.get_global_default("company") or "",
            vat_number=settings.vat_number,
            invoice_datetime=invoice_datetime,
            total_with_vat=grand_total,
            vat_amount=tax_amount,
            uuid=inv_uuid,
            invoice_hash=inv_hash,
        )
        log_doc.qr_code_data = qr_data
        log_doc.save(ignore_permissions=True)

        qr_url = save_qr_code_to_file(doc.name, qr_data)

        # 4. Submit to ISTD API
        from jordan_einvoice.utils.api_client import JordanISTDClient

        client = JordanISTDClient(settings)
        response = client.submit_invoice(
            xml_bytes=signed_xml_bytes,
            uuid=inv_uuid,
            invoice_log_name=log_doc.name,
            invoice_type=doc.jordan_invoice_type or "Standard Tax Invoice",
        )

        # 5. Update fields on success
        irn = response.get("irn") or response.get("invoiceReferenceNumber") or ""
        _update_invoice_fields(
            doc=doc,
            uuid=inv_uuid,
            status="Submitted",
            irn=irn,
            qr_url=qr_url,
        )

        log_doc.status = "Submitted"
        log_doc.irn = irn
        log_doc.qr_code_image = qr_url
        log_doc.submission_date = now_datetime()
        log_doc.response_code = str(response.get("statusCode") or "200")
        log_doc.response_message = response.get("message") or "Success"
        log_doc.error_message = None
        log_doc.save(ignore_permissions=True)
        frappe.db.commit()

        if settings.notify_on_success and settings.notification_email:
            _send_notification(
                settings.notification_email,
                subject=f"eInvoice Submitted: {doc.name}",
                message=f"Invoice {doc.name} was successfully submitted to Jordan ISTD eFatoora.\nUUID: {inv_uuid}\nIRN: {irn}",
            )

    except Exception as e:
        import traceback

        tb = traceback.format_exc()
        log_doc.status = "Failed"
        log_doc.error_message = f"{str(e)}\n\n{tb}"
        log_doc.retry_count = (log_doc.retry_count or 0) + 1
        log_doc.save(ignore_permissions=True)
        frappe.db.commit()

        _update_invoice_fields(doc=doc, uuid=inv_uuid, status="Rejected")

        frappe.log_error(title="Jordan eFatoora Submission Failed", message=tb)

        if settings.notify_on_failure and settings.notification_email:
            _send_notification(
                settings.notification_email,
                subject=f"eInvoice Failed: {doc.name}",
                message=f"Invoice {doc.name} failed to submit to Jordan ISTD eFatoora.\nError: {str(e)}",
            )

        if not retry:
            frappe.msgprint(
                _("eInvoice submission to ISTD failed: {0}. The invoice has been saved and will be retried.").format(str(e)),
                title=_("Jordan eFatoora Warning"),
                indicator="orange",
                alert=True,
            )


def cancel_einvoice(doc, reason: str = "Invoice Cancelled"):
    """Cancel a previously submitted invoice with ISTD."""
    settings = _get_settings()
    if not settings:
        return

    uuid = doc.jordan_einvoice_uuid
    if not uuid:
        return

    log_name = frappe.db.get_value(
        "Jordan eInvoice Log",
        {"reference_doctype": doc.doctype, "reference_name": doc.name},
        "name",
    )

    try:
        from jordan_einvoice.utils.api_client import JordanISTDClient

        client = JordanISTDClient(settings)
        client.cancel_invoice(uuid=uuid, reason=reason, invoice_log_name=log_name or "")

        _update_invoice_fields(doc=doc, uuid=uuid, status="Cancelled")

        if log_name:
            frappe.db.set_value("Jordan eInvoice Log", log_name, "status", "Cancelled")
            frappe.db.commit()

    except Exception as e:
        frappe.log_error(title="Jordan eFatoora Cancellation Failed", message=str(e))
        frappe.msgprint(
            _("eInvoice cancellation failed: {0}").format(str(e)),
            title=_("Jordan eFatoora Warning"),
            indicator="orange",
        )


# ------------------------------------------------------------------
# Internal helpers
# ------------------------------------------------------------------

def _get_settings():
    """Load the singleton settings doc; return None if not configured."""
    try:
        return frappe.get_single("Jordan eInvoice Settings")
    except Exception:
        return None


def _get_or_create_log(doc, uuid: str, retry: bool = False):
    """Return existing or new Jordan eInvoice Log for this invoice."""
    existing = frappe.db.get_value(
        "Jordan eInvoice Log",
        {"reference_doctype": doc.doctype, "reference_name": doc.name},
        "name",
    )
    if existing and not retry:
        return frappe.get_doc("Jordan eInvoice Log", existing)

    log = frappe.new_doc("Jordan eInvoice Log")
    log.reference_doctype = doc.doctype
    log.reference_name = doc.name
    log.invoice_number = doc.name
    log.invoice_date = doc.posting_date
    log.invoice_type = getattr(doc, "jordan_invoice_type", "Standard Tax Invoice")
    log.customer = doc.customer
    log.customer_trn = _get_customer_trn(doc.customer)
    log.total_amount = doc.grand_total
    log.vat_amount = doc.total_taxes_and_charges
    log.uuid = uuid
    log.status = "Pending"
    log.insert(ignore_permissions=True)
    return log


def _get_customer_trn(customer_name: str) -> str:
    """Fetch the customer's TRN from the Customer master."""
    return (
        frappe.db.get_value("Customer", customer_name, "jordan_tax_number")
        or frappe.db.get_value("Customer", customer_name, "tax_id")
        or ""
    )


def _update_invoice_fields(doc, uuid: str, status: str, irn: str = "", qr_url: str = ""):
    """Update the eFatoora custom fields on the source invoice (without triggering hooks)."""
    updates = {
        "jordan_einvoice_uuid": uuid,
        "jordan_einvoice_status": status,
    }
    if irn:
        updates["jordan_irn"] = irn
    if qr_url:
        updates["jordan_qr_code"] = qr_url
    if status == "Submitted":
        updates["jordan_einvoice_submission_date"] = now_datetime()

    frappe.db.set_value(doc.doctype, doc.name, updates, update_modified=False)
    # Keep in-memory doc in sync
    for k, v in updates.items():
        if hasattr(doc, k):
            setattr(doc, k, v)


def _send_notification(email: str, subject: str, message: str):
    """Send an email notification."""
    try:
        frappe.sendmail(recipients=[email], subject=subject, message=message)
    except Exception:
        pass
