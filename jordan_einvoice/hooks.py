from . import __version__ as app_version

app_name = "jordan_einvoice"
app_title = "Jordan eFatoora"
app_publisher = "Your Company"
app_description = "ERPNext integration with Jordan ISTD eFatoora e-invoicing system"
app_email = "support@yourcompany.com"
app_license = "MIT"
app_version = app_version

# Required Apps
required_apps = ["erpnext"]

# Includes in <head>
app_include_css = "/assets/jordan_einvoice/css/jordan_einvoice.css"
app_include_js = "/assets/jordan_einvoice/js/jordan_einvoice.js"

# DocType JavaScript
doctype_js = {
    "Sales Invoice": "public/js/sales_invoice.js",
    "POS Invoice": "public/js/pos_invoice.js",
}

# Document Events
doc_events = {
    "Sales Invoice": {
        "on_submit": "jordan_einvoice.utils.einvoice_handler.on_sales_invoice_submit",
        "on_cancel": "jordan_einvoice.utils.einvoice_handler.on_sales_invoice_cancel",
    },
    "POS Invoice": {
        "on_submit": "jordan_einvoice.utils.einvoice_handler.on_pos_invoice_submit",
        "on_cancel": "jordan_einvoice.utils.einvoice_handler.on_pos_invoice_cancel",
    },
}

# Scheduled Tasks
scheduler_events = {
    "daily": [
        "jordan_einvoice.utils.scheduler.retry_failed_submissions",
    ],
    "hourly": [
        "jordan_einvoice.utils.scheduler.sync_invoice_status",
    ],
}

# Fixtures
fixtures = [
    {
        "dt": "Custom Field",
        "filters": [["module", "=", "Jordan eFatoora"]],
    },
    {
        "dt": "Property Setter",
        "filters": [["module", "=", "Jordan eFatoora"]],
    },
    {
        "dt": "Workspace",
        "filters": [["module", "=", "Jordan eFatoora"]],
    },
]

# Permissions
permission_query_conditions = {
    "Jordan eInvoice Log": "jordan_einvoice.jordan_einvoice_module.doctype.jordan_einvoice_log.jordan_einvoice_log.get_permission_query_conditions",
}

# Installation
after_install = "jordan_einvoice.install.after_install"
before_uninstall = "jordan_einvoice.install.before_uninstall"

# Override Whitelisted Methods
override_whitelisted_methods = {}

# Override DocType Classes
override_doctype_class = {}

# Jinja Templates
jinja = {
    "methods": ["jordan_einvoice.utils.jinja.get_qr_code_svg"],
}
