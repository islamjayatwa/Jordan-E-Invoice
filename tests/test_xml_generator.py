"""
Unit tests for Jordan eFatoora UBL 2.1 XML generator.
Run with: bench run-tests --app jordan_einvoice
"""

import unittest
from unittest.mock import MagicMock, patch
from lxml import etree


UBL_INVOICE_NS = "urn:oasis:names:specification:ubl:schema:xsd:Invoice-2"
CBC = "urn:oasis:names:specification:ubl:schema:xsd:CommonBasicComponents-2"
CAC = "urn:oasis:names:specification:ubl:schema:xsd:CommonAggregateComponents-2"


def _make_mock_invoice():
    """Build a minimal mock Sales Invoice."""
    invoice = MagicMock()
    invoice.name = "SINV-2024-0001"
    invoice.posting_date = "2024-06-15"
    invoice.customer = "Test Customer"
    invoice.customer_name = "Test Customer Co."
    invoice.currency = "JOD"
    invoice.net_total = 1000.0
    invoice.total_taxes_and_charges = 160.0
    invoice.grand_total = 1160.0
    invoice.discount_amount = 0.0
    invoice.due_date = "2024-07-15"
    invoice.jordan_invoice_type = "Standard Tax Invoice"
    invoice.is_return = False
    invoice.return_against = None

    # One tax row
    tax_row = MagicMock()
    tax_row.rate = 16.0
    tax_row.tax_amount = 160.0
    tax_row.base_tax_amount_after_discount_amount = 1000.0
    invoice.taxes = [tax_row]

    # One item row
    item_row = MagicMock()
    item_row.item_code = "ITEM-001"
    item_row.item_name = "Test Item"
    item_row.description = "Test Item Description"
    item_row.qty = 5.0
    item_row.rate = 200.0
    item_row.amount = 1000.0
    item_row.item_tax_rate = 16.0
    invoice.items = [item_row]

    return invoice


def _make_mock_settings():
    """Build a minimal mock Jordan eInvoice Settings."""
    settings = MagicMock()
    settings.vat_number = "123456789012345"
    settings.company = "Test Company"
    settings.company_city = "Amman"
    settings.company_country = "JO"
    settings.certificate = None
    settings.private_key = None
    settings.get_api_endpoint.return_value = "https://sandbox.efatura.istd.gov.jo/api/v1"
    return settings


class TestUBLXMLGenerator(unittest.TestCase):

    def setUp(self):
        self.invoice = _make_mock_invoice()
        self.settings = _make_mock_settings()

    @patch("frappe.defaults.get_global_default", return_value="Test Company LLC")
    @patch("frappe.db.get_value", return_value=None)
    @patch("frappe.get_cached_doc")
    def _generate(self, mock_get_cached, mock_db, mock_default):
        """Generate XML using mocked Frappe calls."""
        from jordan_einvoice.utils.xml_generator import JordanUBLInvoiceGenerator

        mock_customer = MagicMock()
        mock_customer.jordan_tax_number = "987654321098765"
        mock_customer.tax_id = None
        mock_get_cached.return_value = mock_customer

        gen = JordanUBLInvoiceGenerator(
            self.invoice, self.settings, "test-uuid-1234-5678-abcd-ef0123456789"
        )
        return gen.generate()

    @patch("frappe.defaults.get_global_default", return_value="Test Company LLC")
    @patch("frappe.db.get_value", return_value=None)
    @patch("frappe.get_cached_doc")
    def test_xml_is_valid_utf8(self, mock_get_cached, mock_db, mock_default):
        mock_customer = MagicMock()
        mock_customer.jordan_tax_number = "987654321098765"
        mock_customer.tax_id = None
        mock_get_cached.return_value = mock_customer

        from jordan_einvoice.utils.xml_generator import JordanUBLInvoiceGenerator

        gen = JordanUBLInvoiceGenerator(self.invoice, self.settings)
        xml_bytes = gen.generate()

        self.assertIsInstance(xml_bytes, bytes)
        decoded = xml_bytes.decode("utf-8")
        self.assertIn('encoding="UTF-8"', decoded)

    @patch("frappe.defaults.get_global_default", return_value="Test Company LLC")
    @patch("frappe.db.get_value", return_value=None)
    @patch("frappe.get_cached_doc")
    def test_xml_is_parseable(self, mock_get_cached, mock_db, mock_default):
        mock_customer = MagicMock()
        mock_customer.jordan_tax_number = "987654321098765"
        mock_customer.tax_id = None
        mock_get_cached.return_value = mock_customer

        from jordan_einvoice.utils.xml_generator import JordanUBLInvoiceGenerator

        gen = JordanUBLInvoiceGenerator(self.invoice, self.settings)
        xml_bytes = gen.generate()
        root = etree.fromstring(xml_bytes)
        self.assertIsNotNone(root)

    @patch("frappe.defaults.get_global_default", return_value="Test Company LLC")
    @patch("frappe.db.get_value", return_value=None)
    @patch("frappe.get_cached_doc")
    def test_mandatory_fields_present(self, mock_get_cached, mock_db, mock_default):
        mock_customer = MagicMock()
        mock_customer.jordan_tax_number = "987654321098765"
        mock_customer.tax_id = None
        mock_get_cached.return_value = mock_customer

        from jordan_einvoice.utils.xml_generator import JordanUBLInvoiceGenerator

        gen = JordanUBLInvoiceGenerator(
            self.invoice, self.settings, "test-uuid-0000-0000-0000-000000000000"
        )
        xml_bytes = gen.generate()
        root = etree.fromstring(xml_bytes)

        def find(tag, ns):
            return root.find(f".//{{{ns}}}{tag}")

        # UUID
        uuid_el = find("UUID", CBC)
        self.assertIsNotNone(uuid_el, "UUID element missing")
        self.assertEqual(uuid_el.text, "test-uuid-0000-0000-0000-000000000000")

        # Invoice ID
        id_el = find("ID", CBC)
        self.assertIsNotNone(id_el, "ID element missing")
        self.assertEqual(id_el.text, "SINV-2024-0001")

        # Issue Date
        date_el = find("IssueDate", CBC)
        self.assertIsNotNone(date_el, "IssueDate missing")
        self.assertEqual(date_el.text, "2024-06-15")

        # Currency
        currency_el = find("DocumentCurrencyCode", CBC)
        self.assertIsNotNone(currency_el, "DocumentCurrencyCode missing")
        self.assertEqual(currency_el.text, "JOD")

    @patch("frappe.defaults.get_global_default", return_value="Test Company LLC")
    @patch("frappe.db.get_value", return_value=None)
    @patch("frappe.get_cached_doc")
    def test_invoice_type_code_standard(self, mock_get_cached, mock_db, mock_default):
        mock_customer = MagicMock()
        mock_customer.jordan_tax_number = "987654321098765"
        mock_customer.tax_id = None
        mock_get_cached.return_value = mock_customer

        from jordan_einvoice.utils.xml_generator import JordanUBLInvoiceGenerator

        self.invoice.jordan_invoice_type = "Standard Tax Invoice"
        gen = JordanUBLInvoiceGenerator(self.invoice, self.settings)
        xml_bytes = gen.generate()
        root = etree.fromstring(xml_bytes)
        type_code = root.find(f"{{{CBC}}}InvoiceTypeCode")
        self.assertIsNotNone(type_code)
        self.assertEqual(type_code.text, "388")

    @patch("frappe.defaults.get_global_default", return_value="Test Company LLC")
    @patch("frappe.db.get_value", return_value=None)
    @patch("frappe.get_cached_doc")
    def test_credit_note_type_code(self, mock_get_cached, mock_db, mock_default):
        mock_customer = MagicMock()
        mock_customer.jordan_tax_number = "987654321098765"
        mock_customer.tax_id = None
        mock_get_cached.return_value = mock_customer

        from jordan_einvoice.utils.xml_generator import JordanUBLInvoiceGenerator

        self.invoice.jordan_invoice_type = "Credit Note"
        self.invoice.return_against = "SINV-2024-0000"
        gen = JordanUBLInvoiceGenerator(self.invoice, self.settings)
        xml_bytes = gen.generate()
        root = etree.fromstring(xml_bytes)
        type_code = root.find(f"{{{CBC}}}InvoiceTypeCode")
        self.assertEqual(type_code.text, "381")


class TestTLVQRCode(unittest.TestCase):

    def test_tlv_encoding_and_decoding(self):
        from jordan_einvoice.utils.qr_code import build_qr_tlv
        import base64, struct

        qr_data = build_qr_tlv(
            seller_name="Test Company LLC",
            vat_number="123456789012345",
            invoice_datetime="2024-06-15T10:30:00Z",
            total_with_vat="1160.00",
            vat_amount="160.00",
            uuid="test-uuid-1234",
            invoice_hash="abc123def456",
        )

        # Decode and verify
        raw = base64.b64decode(qr_data)
        idx = 0
        tags = {}
        while idx < len(raw):
            tag = raw[idx]
            length = raw[idx + 1]
            value = raw[idx + 2 : idx + 2 + length].decode("utf-8")
            tags[tag] = value
            idx += 2 + length

        self.assertEqual(tags[1], "Test Company LLC")
        self.assertEqual(tags[2], "123456789012345")
        self.assertEqual(tags[3], "2024-06-15T10:30:00Z")
        self.assertEqual(tags[4], "1160.00")
        self.assertEqual(tags[5], "160.00")
        self.assertEqual(tags[6], "test-uuid-1234")
        self.assertEqual(tags[7], "abc123def456")

    def test_qr_image_is_png(self):
        from jordan_einvoice.utils.qr_code import build_qr_tlv, generate_qr_code_image

        qr_data = build_qr_tlv(
            seller_name="Test Co",
            vat_number="000000000000000",
            invoice_datetime="2024-01-01T00:00:00Z",
            total_with_vat="100.00",
            vat_amount="16.00",
            uuid="uuid-test",
        )
        png_bytes = generate_qr_code_image(qr_data)
        # PNG magic bytes: 0x89 0x50 0x4E 0x47
        self.assertEqual(png_bytes[:4], b"\x89PNG")


if __name__ == "__main__":
    unittest.main()
