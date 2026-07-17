"""
Jordan eFatoora — whitelisted API endpoints for UI-triggered actions.
"""

import frappe
from frappe import _


@frappe.whitelist()
def submit_einvoice_from_ui(doctype: str, docname: str):
    """
    Manually submit an eInvoice from the Sales Invoice / POS Invoice form.
    Called via frappe.call() from the client-side JS.
    """
    allowed_doctypes = ("Sales Invoice", "POS Invoice")
    if doctype not in allowed_doctypes:
        frappe.throw(_("Invalid DocType for eInvoice submission."))

    doc = frappe.get_doc(doctype, docname)
    if doc.docstatus != 1:
        frappe.throw(_("Only submitted invoices can be sent to eFatoora."))

    from jordan_einvoice.utils.einvoice_handler import submit_einvoice

    submit_einvoice(doc, retry=True)
    return {"status": "ok", "uuid": doc.get("jordan_einvoice_uuid")}


@frappe.whitelist()
def get_einvoice_log(doctype: str, docname: str):
    """Return the eInvoice log summary for an invoice."""
    log_name = frappe.db.get_value(
        "Jordan eInvoice Log",
        {"reference_doctype": doctype, "reference_name": docname},
        "name",
    )
    if not log_name:
        return None
    return frappe.get_doc("Jordan eInvoice Log", log_name).as_dict()


@frappe.whitelist()
def test_istd_connection():
    """Test the ISTD API connection (System Manager only)."""
    frappe.only_for("System Manager")
    settings = frappe.get_single("Jordan eInvoice Settings")
    from jordan_einvoice.utils.api_client import JordanISTDClient

    client = JordanISTDClient(settings)
    return client.health_check()
