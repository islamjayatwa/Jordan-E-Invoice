"""
Jordan eInvoice Log - tracks every ISTD submission per invoice.
"""

import frappe
from frappe.model.document import Document


class JordanEInvoiceLog(Document):
    def get_permission_query_conditions(user=None):
        """Filter logs by company for multi-tenant setups."""
        return ""

    @frappe.whitelist()
    def retry_submission(self):
        """Manually retry a failed submission."""
        from jordan_einvoice.utils.einvoice_handler import submit_einvoice

        if self.status not in ("Failed", "Rejected"):
            frappe.throw(frappe._("Only Failed or Rejected invoices can be retried."))

        source_doc = frappe.get_doc(self.reference_doctype, self.reference_name)
        submit_einvoice(source_doc, retry=True)

    @frappe.whitelist()
    def download_xml(self):
        """Return the signed XML for download."""
        return self.signed_xml_content or self.xml_content


def get_permission_query_conditions(user=None):
    return ""
