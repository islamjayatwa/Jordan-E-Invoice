"""
Installation and uninstallation hooks for Jordan eFatoora app.
"""

import frappe
from frappe import _


def after_install():
    """Run after app installation."""
    create_custom_fields()
    create_property_setters()
    create_default_settings()
    create_module_def()
    create_workspace()
    frappe.db.commit()
    frappe.msgprint(
        _("Jordan eFatoora app installed successfully. Please configure your ISTD credentials in Jordan eInvoice Settings."),
        title=_("Installation Complete"),
        indicator="green",
    )


def before_uninstall():
    """Run before app uninstallation."""
    remove_custom_fields()
    remove_property_setters()


def create_custom_fields():
    """Create custom fields on Sales Invoice and related doctypes."""
    from frappe.custom.doctype.custom_field.custom_field import create_custom_fields as _create

    custom_fields = {
        "Sales Invoice": [
            {
                "fieldname": "jordan_einvoice_section",
                "label": "Jordan eFatoora",
                "fieldtype": "Section Break",
                "insert_after": "against_income_account",
                "collapsible": 1,
                "collapsible_depends_on": "jordan_einvoice_uuid",
            },
            {
                "fieldname": "jordan_einvoice_uuid",
                "label": "eInvoice UUID",
                "fieldtype": "Data",
                "insert_after": "jordan_einvoice_section",
                "read_only": 1,
                "no_copy": 1,
                "print_hide": 1,
            },
            {
                "fieldname": "jordan_einvoice_status",
                "label": "eInvoice Status",
                "fieldtype": "Select",
                "options": "\nPending\nSubmitted\nRejected\nCancelled",
                "insert_after": "jordan_einvoice_uuid",
                "read_only": 1,
                "no_copy": 1,
                "in_list_view": 1,
            },
            {
                "fieldname": "jordan_einvoice_cb",
                "fieldtype": "Column Break",
                "insert_after": "jordan_einvoice_status",
            },
            {
                "fieldname": "jordan_qr_code",
                "label": "QR Code",
                "fieldtype": "Attach Image",
                "insert_after": "jordan_einvoice_cb",
                "read_only": 1,
                "no_copy": 1,
                "print_hide": 0,
            },
            {
                "fieldname": "jordan_einvoice_submission_date",
                "label": "eInvoice Submission Date",
                "fieldtype": "Datetime",
                "insert_after": "jordan_qr_code",
                "read_only": 1,
                "no_copy": 1,
            },
            {
                "fieldname": "jordan_invoice_type",
                "label": "Invoice Type (Jordan)",
                "fieldtype": "Select",
                "options": "Standard Tax Invoice\nSimplified Tax Invoice\nDebit Note\nCredit Note",
                "insert_after": "jordan_einvoice_submission_date",
                "default": "Standard Tax Invoice",
            },
            {
                "fieldname": "jordan_einvoice_xml",
                "label": "eInvoice XML",
                "fieldtype": "Long Text",
                "insert_after": "jordan_invoice_type",
                "read_only": 1,
                "no_copy": 1,
                "print_hide": 1,
                "hidden": 1,
            },
            {
                "fieldname": "jordan_irn",
                "label": "IRN (Invoice Reference Number)",
                "fieldtype": "Data",
                "insert_after": "jordan_einvoice_xml",
                "read_only": 1,
                "no_copy": 1,
            },
        ],
        "POS Invoice": [
            {
                "fieldname": "jordan_einvoice_section",
                "label": "Jordan eFatoora",
                "fieldtype": "Section Break",
                "insert_after": "remarks",
                "collapsible": 1,
            },
            {
                "fieldname": "jordan_einvoice_uuid",
                "label": "eInvoice UUID",
                "fieldtype": "Data",
                "insert_after": "jordan_einvoice_section",
                "read_only": 1,
                "no_copy": 1,
            },
            {
                "fieldname": "jordan_einvoice_status",
                "label": "eInvoice Status",
                "fieldtype": "Select",
                "options": "\nPending\nSubmitted\nRejected\nCancelled",
                "insert_after": "jordan_einvoice_uuid",
                "read_only": 1,
                "no_copy": 1,
            },
            {
                "fieldname": "jordan_qr_code",
                "label": "QR Code",
                "fieldtype": "Attach Image",
                "insert_after": "jordan_einvoice_status",
                "read_only": 1,
                "no_copy": 1,
            },
            {
                "fieldname": "jordan_invoice_type",
                "label": "Invoice Type (Jordan)",
                "fieldtype": "Select",
                "options": "Simplified Tax Invoice\nStandard Tax Invoice",
                "insert_after": "jordan_qr_code",
                "default": "Simplified Tax Invoice",
            },
        ],
        "Customer": [
            {
                "fieldname": "jordan_tax_number",
                "label": "Tax Registration Number (TRN)",
                "fieldtype": "Data",
                "insert_after": "tax_id",
                "description": "Jordan Income & Sales Tax Department registration number",
            },
            {
                "fieldname": "jordan_national_id",
                "label": "National ID / Commercial Registration",
                "fieldtype": "Data",
                "insert_after": "jordan_tax_number",
            },
        ],
        "Company": [
            {
                "fieldname": "jordan_istd_section",
                "label": "Jordan ISTD Settings",
                "fieldtype": "Section Break",
                "insert_after": "date_of_establishment",
                "collapsible": 1,
            },
            {
                "fieldname": "jordan_tax_number",
                "label": "Tax Registration Number (TRN)",
                "fieldtype": "Data",
                "insert_after": "jordan_istd_section",
            },
            {
                "fieldname": "jordan_commercial_registration",
                "label": "Commercial Registration Number",
                "fieldtype": "Data",
                "insert_after": "jordan_tax_number",
            },
        ],
    }

    _create(custom_fields, update=True)


def create_property_setters():
    """Create property setters."""
    pass


def create_default_settings():
    """Create default Jordan eInvoice Settings document."""
    if not frappe.db.exists("Jordan eInvoice Settings", "Jordan eInvoice Settings"):
        doc = frappe.new_doc("Jordan eInvoice Settings")
        doc.insert(ignore_permissions=True)


def create_module_def():
    """Ensure the Module Def record exists for Jordan eFatoora."""
    if not frappe.db.exists("Module Def", "Jordan eFatoora"):
        frappe.get_doc({
            "doctype": "Module Def",
            "module_name": "Jordan eFatoora",
            "app_name": "jordan_einvoice",
        }).insert(ignore_permissions=True)


def create_workspace():
    """Create the Jordan eFatoora workspace for the v15 sidebar."""
    if frappe.db.exists("Workspace", "Jordan eFatoora"):
        return

    ws = frappe.get_doc({
        "doctype": "Workspace",
        "name": "Jordan eFatoora",
        "label": "Jordan eFatoora",
        "title": "Jordan eFatoora",
        "module": "Jordan eFatoora",
        "public": 1,
        "is_hidden": 0,
        "hide_custom": 0,
        "for_user": "",
        "parent_page": "",
        "sequence_id": 99,
        "shortcuts": [
            {
                "type": "DocType",
                "label": "Jordan eInvoice Settings",
                "link_to": "Jordan eInvoice Settings",
                "color": "Blue",
                "idx": 1,
            },
            {
                "type": "DocType",
                "label": "Jordan eInvoice Log",
                "link_to": "Jordan eInvoice Log",
                "color": "Green",
                "idx": 2,
            },
            {
                "type": "DocType",
                "label": "Jordan eInvoice Request",
                "link_to": "Jordan eInvoice Request",
                "color": "Orange",
                "idx": 3,
            },
        ],
    })
    ws.insert(ignore_permissions=True)


def remove_custom_fields():
    """Remove custom fields created by this app."""
    frappe.db.delete("Custom Field", {"module": "Jordan eFatoora"})


def remove_property_setters():
    """Remove property setters created by this app."""
    frappe.db.delete("Property Setter", {"module": "Jordan eFatoora"})
