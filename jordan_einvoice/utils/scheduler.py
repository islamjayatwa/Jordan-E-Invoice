"""
Jordan eFatoora — Scheduled tasks.
"""

import frappe


def retry_failed_submissions():
    """
    Daily scheduled task: retry eInvoice submissions that have failed.
    Respects the max_retry_attempts setting.
    """
    settings = frappe.get_single("Jordan eInvoice Settings")
    if not settings.retry_failed_submissions:
        return

    max_retries = settings.max_retry_attempts or 3

    failed_logs = frappe.get_all(
        "Jordan eInvoice Log",
        filters={"status": "Failed", "retry_count": ["<", max_retries]},
        fields=["name", "reference_doctype", "reference_name"],
        limit=50,
    )

    for log in failed_logs:
        try:
            doc = frappe.get_doc(log.reference_doctype, log.reference_name)
            from jordan_einvoice.utils.einvoice_handler import submit_einvoice

            submit_einvoice(doc, retry=True)
        except Exception as e:
            frappe.log_error(
                title=f"Jordan eFatoora Retry Failed: {log.reference_name}",
                message=str(e),
            )


def sync_invoice_status():
    """
    Hourly scheduled task: poll ISTD for status of Pending invoices.
    """
    pending_logs = frappe.get_all(
        "Jordan eInvoice Log",
        filters={"status": "Pending"},
        fields=["name", "uuid", "reference_doctype", "reference_name"],
        limit=20,
    )

    if not pending_logs:
        return

    settings = frappe.get_single("Jordan eInvoice Settings")
    from jordan_einvoice.utils.api_client import JordanISTDClient

    client = JordanISTDClient(settings)

    for log in pending_logs:
        if not log.uuid:
            continue
        try:
            response = client.get_invoice_status(log.uuid)
            status_raw = response.get("status") or response.get("invoiceStatus") or ""
            status_map = {
                "CLEARED": "Submitted",
                "REPORTED": "Submitted",
                "SUBMITTED": "Submitted",
                "REJECTED": "Rejected",
                "CANCELLED": "Cancelled",
            }
            new_status = status_map.get(status_raw.upper(), "Pending")
            if new_status != "Pending":
                frappe.db.set_value("Jordan eInvoice Log", log.name, "status", new_status)
                frappe.db.set_value(
                    log.reference_doctype,
                    log.reference_name,
                    "jordan_einvoice_status",
                    new_status,
                )
        except Exception as e:
            frappe.log_error(
                title=f"Jordan eFatoora Status Sync Failed: {log.name}",
                message=str(e),
            )
