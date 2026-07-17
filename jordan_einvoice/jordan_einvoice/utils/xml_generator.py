"""
Jordan eFatoora — UBL 2.1 XML invoice generator.

Generates compliant XML invoices conforming to the Jordan Income & Sales Tax
Department (ISTD) eFatoora technical specification, based on the OASIS
Universal Business Language (UBL) 2.1 standard.
"""

import uuid
from datetime import datetime, timezone

import frappe
from frappe import _
from lxml import etree


# XML Namespace declarations required by ISTD specification
NAMESPACES = {
    None: "urn:oasis:names:specification:ubl:schema:xsd:Invoice-2",
    "cac": "urn:oasis:names:specification:ubl:schema:xsd:CommonAggregateComponents-2",
    "cbc": "urn:oasis:names:specification:ubl:schema:xsd:CommonBasicComponents-2",
    "ext": "urn:oasis:names:specification:ubl:schema:xsd:CommonExtensionComponents-2",
    "xsi": "http://www.w3.org/2001/XMLSchema-instance",
    "xades": "http://uri.etsi.org/01903/v1.3.2#",
    "ds": "http://www.w3.org/2000/09/xmldsig#",
}

CAC = "urn:oasis:names:specification:ubl:schema:xsd:CommonAggregateComponents-2"
CBC = "urn:oasis:names:specification:ubl:schema:xsd:CommonBasicComponents-2"
EXT = "urn:oasis:names:specification:ubl:schema:xsd:CommonExtensionComponents-2"


def cac(tag):
    return f"{{{CAC}}}{tag}"


def cbc(tag):
    return f"{{{CBC}}}{tag}"


def ext_tag(tag):
    return f"{{{EXT}}}{tag}"


class JordanUBLInvoiceGenerator:
    """
    Generates a UBL 2.1 XML document for Jordan eFatoora.

    Supports:
      - Standard Tax Invoice (B2B, full invoice)
      - Simplified Tax Invoice (B2C, POS)
      - Credit Note
      - Debit Note
    """

    INVOICE_TYPE_CODES = {
        "Standard Tax Invoice": "388",
        "Simplified Tax Invoice": "388",
        "Credit Note": "381",
        "Debit Note": "383",
    }

    def __init__(self, invoice_doc, settings, invoice_uuid=None):
        self.invoice = invoice_doc
        self.settings = settings
        self.uuid = invoice_uuid or str(uuid.uuid4())
        self.invoice_type = getattr(invoice_doc, "jordan_invoice_type", "Standard Tax Invoice")

    def generate(self):
        """Generate and return the UBL XML as a UTF-8 encoded byte string."""
        root = self._build_root()
        self._add_extensions(root)
        self._add_header(root)
        self._add_accounting_supplier(root)
        self._add_accounting_customer(root)
        self._add_payment_means(root)
        self._add_tax_totals(root)
        self._add_legal_monetary_total(root)
        self._add_invoice_lines(root)
        return etree.tostring(root, xml_declaration=True, encoding="UTF-8", pretty_print=True)

    # ------------------------------------------------------------------
    # Root element
    # ------------------------------------------------------------------

    def _build_root(self):
        root = etree.Element("Invoice", nsmap=NAMESPACES)
        root.set(
            f"{{{NAMESPACES['xsi']}}}schemaLocation",
            "urn:oasis:names:specification:ubl:schema:xsd:Invoice-2 UBL-Invoice-2.1.xsd",
        )
        return root

    # ------------------------------------------------------------------
    # Extensions placeholder (for digital signature)
    # ------------------------------------------------------------------

    def _add_extensions(self, root):
        ext_container = etree.SubElement(root, ext_tag("UBLExtensions"))
        ext_el = etree.SubElement(ext_container, ext_tag("UBLExtension"))
        etree.SubElement(ext_el, ext_tag("ExtensionURI")).text = (
            "urn:oasis:names:specification:ubl:dsig:enveloped:xades"
        )
        content = etree.SubElement(ext_el, ext_tag("ExtensionContent"))
        # Placeholder for XAdES-BES signature — populated by digital_signature.py
        sig_placeholder = etree.SubElement(content, "{http://www.w3.org/2000/09/xmldsig#}Signature")
        sig_placeholder.set("Id", "signature")

    # ------------------------------------------------------------------
    # Invoice header fields
    # ------------------------------------------------------------------

    def _add_header(self, root):
        invoice = self.invoice
        inv_date = frappe.utils.getdate(invoice.posting_date)
        inv_time = datetime.now(timezone.utc).strftime("%H:%M:%S")

        etree.SubElement(root, cbc("UBLVersionID")).text = "2.1"
        etree.SubElement(root, cbc("ProfileID")).text = "reporting:1.0"
        etree.SubElement(root, cbc("ID")).text = invoice.name
        etree.SubElement(root, cbc("UUID")).text = self.uuid
        etree.SubElement(root, cbc("IssueDate")).text = str(inv_date)
        etree.SubElement(root, cbc("IssueTime")).text = inv_time

        type_code = self.INVOICE_TYPE_CODES.get(self.invoice_type, "388")
        etree.SubElement(root, cbc("InvoiceTypeCode")).text = type_code

        etree.SubElement(root, cbc("DocumentCurrencyCode")).text = (
            invoice.currency if invoice.currency else "JOD"
        )
        etree.SubElement(root, cbc("TaxCurrencyCode")).text = "JOD"

        # Previous invoice reference for credit/debit notes
        if self.invoice_type in ("Credit Note", "Debit Note"):
            if hasattr(invoice, "return_against") and invoice.return_against:
                billing_ref = etree.SubElement(root, cac("BillingReference"))
                inv_doc_ref = etree.SubElement(billing_ref, cac("InvoiceDocumentReference"))
                etree.SubElement(inv_doc_ref, cbc("ID")).text = invoice.return_against

    # ------------------------------------------------------------------
    # Supplier (seller) party
    # ------------------------------------------------------------------

    def _add_accounting_supplier(self, root):
        s = self.settings
        supplier_party = etree.SubElement(root, cac("AccountingSupplierParty"))
        party = etree.SubElement(supplier_party, cac("Party"))

        # Party identification
        party_id = etree.SubElement(party, cac("PartyIdentification"))
        etree.SubElement(party_id, cbc("ID"), schemeID="TIN").text = s.vat_number

        # Name
        party_name = etree.SubElement(party, cac("PartyName"))
        etree.SubElement(party_name, cbc("Name")).text = frappe.defaults.get_global_default("company")

        # Address
        postal_address = etree.SubElement(party, cac("PostalAddress"))
        address = self._get_company_address()
        if address:
            etree.SubElement(postal_address, cbc("StreetName")).text = address.get("address_line1", "")
            etree.SubElement(postal_address, cbc("CityName")).text = address.get("city", "Amman")
        else:
            etree.SubElement(postal_address, cbc("CityName")).text = s.company_city or "Amman"

        country_el = etree.SubElement(postal_address, cac("Country"))
        etree.SubElement(country_el, cbc("IdentificationCode")).text = "JO"

        # Tax scheme
        party_tax = etree.SubElement(party, cac("PartyTaxScheme"))
        etree.SubElement(party_tax, cbc("CompanyID")).text = s.vat_number
        tax_scheme = etree.SubElement(party_tax, cac("TaxScheme"))
        etree.SubElement(tax_scheme, cbc("ID")).text = "VAT"

        # Legal entity
        legal = etree.SubElement(party, cac("PartyLegalEntity"))
        etree.SubElement(legal, cbc("RegistrationName")).text = frappe.defaults.get_global_default("company")
        etree.SubElement(legal, cbc("CompanyID")).text = s.vat_number

    # ------------------------------------------------------------------
    # Customer (buyer) party
    # ------------------------------------------------------------------

    def _add_accounting_customer(self, root):
        invoice = self.invoice
        customer_party = etree.SubElement(root, cac("AccountingCustomerParty"))
        party = etree.SubElement(customer_party, cac("Party"))

        is_simplified = self.invoice_type == "Simplified Tax Invoice"

        # For B2B (standard), include customer TRN
        customer_trn = None
        if not is_simplified:
            customer_doc = frappe.get_cached_doc("Customer", invoice.customer)
            customer_trn = getattr(customer_doc, "jordan_tax_number", None) or getattr(
                customer_doc, "tax_id", None
            )

        if customer_trn:
            party_id = etree.SubElement(party, cac("PartyIdentification"))
            etree.SubElement(party_id, cbc("ID"), schemeID="TIN").text = customer_trn

        party_name = etree.SubElement(party, cac("PartyName"))
        etree.SubElement(party_name, cbc("Name")).text = invoice.customer_name or invoice.customer

        postal_address = etree.SubElement(party, cac("PostalAddress"))
        # Try to get customer address
        customer_address = self._get_customer_address(invoice)
        if customer_address:
            etree.SubElement(postal_address, cbc("StreetName")).text = customer_address.get("address_line1", "")
            etree.SubElement(postal_address, cbc("CityName")).text = customer_address.get("city", "Amman")
        else:
            etree.SubElement(postal_address, cbc("CityName")).text = "Amman"

        country_el = etree.SubElement(postal_address, cac("Country"))
        etree.SubElement(country_el, cbc("IdentificationCode")).text = "JO"

        if customer_trn:
            party_tax = etree.SubElement(party, cac("PartyTaxScheme"))
            etree.SubElement(party_tax, cbc("CompanyID")).text = customer_trn
            tax_scheme = etree.SubElement(party_tax, cac("TaxScheme"))
            etree.SubElement(tax_scheme, cbc("ID")).text = "VAT"

        legal = etree.SubElement(party, cac("PartyLegalEntity"))
        etree.SubElement(legal, cbc("RegistrationName")).text = invoice.customer_name or invoice.customer

    # ------------------------------------------------------------------
    # Payment means
    # ------------------------------------------------------------------

    def _add_payment_means(self, root):
        invoice = self.invoice
        pm = etree.SubElement(root, cac("PaymentMeans"))
        # Payment means codes: 10=cash, 30=credit transfer, 48=bank card
        etree.SubElement(pm, cbc("PaymentMeansCode")).text = "30"
        if hasattr(invoice, "due_date") and invoice.due_date:
            etree.SubElement(pm, cbc("PaymentDueDate")).text = str(frappe.utils.getdate(invoice.due_date))

    # ------------------------------------------------------------------
    # Tax totals
    # ------------------------------------------------------------------

    def _add_tax_totals(self, root):
        invoice = self.invoice
        currency = invoice.currency if invoice.currency else "JOD"
        tax_total = etree.SubElement(root, cac("TaxTotal"))

        total_tax = sum(row.tax_amount for row in (invoice.taxes or []))
        etree.SubElement(tax_total, cbc("TaxAmount"), currencyID=currency).text = f"{total_tax:.2f}"

        # Group taxes by rate
        tax_groups = {}
        for tax_row in (invoice.taxes or []):
            rate = tax_row.rate or 0
            key = f"{rate}"
            if key not in tax_groups:
                tax_groups[key] = {"taxable_amount": 0.0, "tax_amount": 0.0, "rate": rate}
            tax_groups[key]["taxable_amount"] += tax_row.base_tax_amount_after_discount_amount or 0
            tax_groups[key]["tax_amount"] += tax_row.tax_amount or 0

        for rate_key, values in tax_groups.items():
            sub = etree.SubElement(tax_total, cac("TaxSubtotal"))
            etree.SubElement(sub, cbc("TaxableAmount"), currencyID=currency).text = (
                f"{values['taxable_amount']:.2f}"
            )
            etree.SubElement(sub, cbc("TaxAmount"), currencyID=currency).text = (
                f"{values['tax_amount']:.2f}"
            )
            tax_cat = etree.SubElement(sub, cac("TaxCategory"))
            # S = standard, Z = zero-rated, E = exempt
            cat_id = "S" if values["rate"] > 0 else "Z"
            etree.SubElement(tax_cat, cbc("ID")).text = cat_id
            etree.SubElement(tax_cat, cbc("Percent")).text = f"{values['rate']:.2f}"
            scheme = etree.SubElement(tax_cat, cac("TaxScheme"))
            etree.SubElement(scheme, cbc("ID")).text = "VAT"

    # ------------------------------------------------------------------
    # Legal monetary total
    # ------------------------------------------------------------------

    def _add_legal_monetary_total(self, root):
        invoice = self.invoice
        currency = invoice.currency if invoice.currency else "JOD"
        lmt = etree.SubElement(root, cac("LegalMonetaryTotal"))

        net_amount = invoice.net_total or 0
        tax_amount = invoice.total_taxes_and_charges or 0
        grand_total = invoice.grand_total or 0
        discount = invoice.discount_amount or 0

        etree.SubElement(lmt, cbc("LineExtensionAmount"), currencyID=currency).text = f"{net_amount:.2f}"
        etree.SubElement(lmt, cbc("TaxExclusiveAmount"), currencyID=currency).text = f"{net_amount:.2f}"
        etree.SubElement(lmt, cbc("TaxInclusiveAmount"), currencyID=currency).text = f"{grand_total:.2f}"
        if discount:
            etree.SubElement(lmt, cbc("AllowanceTotalAmount"), currencyID=currency).text = f"{discount:.2f}"
        etree.SubElement(lmt, cbc("PayableAmount"), currencyID=currency).text = f"{grand_total:.2f}"

    # ------------------------------------------------------------------
    # Invoice lines
    # ------------------------------------------------------------------

    def _add_invoice_lines(self, root):
        invoice = self.invoice
        currency = invoice.currency if invoice.currency else "JOD"

        for idx, item in enumerate(invoice.items, start=1):
            line = etree.SubElement(root, cac("InvoiceLine"))
            etree.SubElement(line, cbc("ID")).text = str(idx)
            etree.SubElement(line, cbc("InvoicedQuantity"), unitCode="PCE").text = (
                f"{item.qty:.4f}"
            )
            line_ext_amount = (item.amount or 0)
            etree.SubElement(line, cbc("LineExtensionAmount"), currencyID=currency).text = (
                f"{line_ext_amount:.2f}"
            )

            # Item description
            item_el = etree.SubElement(line, cac("Item"))
            desc = etree.SubElement(item_el, cbc("Description"))
            desc.text = item.description or item.item_name or item.item_code
            name_el = etree.SubElement(item_el, cbc("Name"))
            name_el.text = item.item_name or item.item_code

            # Tax category for the line item
            classified = etree.SubElement(item_el, cac("ClassifiedTaxCategory"))
            etree.SubElement(classified, cbc("ID")).text = "S"
            etree.SubElement(classified, cbc("Percent")).text = f"{item.item_tax_rate or 16.0:.2f}"
            scheme = etree.SubElement(classified, cac("TaxScheme"))
            etree.SubElement(scheme, cbc("ID")).text = "VAT"

            # Price
            price = etree.SubElement(line, cac("Price"))
            etree.SubElement(price, cbc("PriceAmount"), currencyID=currency).text = (
                f"{item.rate:.4f}"
            )
            etree.SubElement(price, cbc("BaseQuantity"), unitCode="PCE").text = "1"

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------

    def _get_company_address(self):
        try:
            addr_name = frappe.db.get_value(
                "Dynamic Link",
                {"link_doctype": "Company", "link_name": self.settings.company, "parenttype": "Address"},
                "parent",
            )
            if addr_name:
                return frappe.db.get_value(
                    "Address", addr_name, ["address_line1", "city", "country"], as_dict=True
                )
        except Exception:
            pass
        return {}

    def _get_customer_address(self, invoice):
        try:
            if hasattr(invoice, "customer_address") and invoice.customer_address:
                return frappe.db.get_value(
                    "Address",
                    invoice.customer_address,
                    ["address_line1", "city", "country"],
                    as_dict=True,
                )
        except Exception:
            pass
        return {}
