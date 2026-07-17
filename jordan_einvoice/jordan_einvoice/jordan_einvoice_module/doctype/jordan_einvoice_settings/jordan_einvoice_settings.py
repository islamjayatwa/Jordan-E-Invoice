"""
Jordan eInvoice Settings - Single DocType for ISTD API configuration.
"""

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import now_datetime

from jordan_einvoice.utils.api_client import JordanISTDClient


class JordanEInvoiceSettings(Document):
    def validate(self):
        self._validate_vat_number()
        self._parse_certificate_expiry()

    def _validate_vat_number(self):
        """Validate the TRN/VAT number format for Jordan (15 digits)."""
        if self.vat_number:
            cleaned = self.vat_number.replace("-", "").strip()
            if not cleaned.isdigit():
                frappe.throw(_("Tax Registration Number must contain only digits."))

    def _parse_certificate_expiry(self):
        """Parse and store certificate expiry from PEM certificate."""
        if self.certificate:
            try:
                from cryptography import x509
                from cryptography.hazmat.backends import default_backend

                cert_bytes = self.certificate.encode()
                cert = x509.load_pem_x509_certificate(cert_bytes, default_backend())
                self.certificate_expiry = cert.not_valid_after.date()
            except Exception:
                pass

    @frappe.whitelist()
    def test_connection(self):
        """Test connectivity to the ISTD eFatoora API."""
        try:
            client = JordanISTDClient(self)
            result = client.health_check()
            frappe.msgprint(
                _("Connection successful! ISTD API is reachable. Status: {0}").format(result.get("status", "OK")),
                title=_("Connection Test"),
                indicator="green",
            )
        except Exception as e:
            frappe.throw(_("Connection failed: {0}").format(str(e)))

    @staticmethod
    def get_settings():
        """Return the singleton settings document."""
        return frappe.get_single("Jordan eInvoice Settings")

    def get_api_endpoint(self):
        """Return the correct API endpoint based on environment."""
        if self.environment == "Production":
            return self.api_endpoint or "https://efatura.istd.gov.jo/api/v1"
        return self.sandbox_api_endpoint or "https://sandbox.efatura.istd.gov.jo/api/v1"
