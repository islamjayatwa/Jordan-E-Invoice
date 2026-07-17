"""Documentation config for Jordan eFatoora."""

from frappe import _


def get_data():
    return [
        {
            "label": _("Jordan eFatoora"),
            "items": [
                {
                    "type": "doctype",
                    "name": "Jordan eInvoice Settings",
                    "label": _("Settings"),
                },
                {
                    "type": "doctype",
                    "name": "Jordan eInvoice Log",
                    "label": _("eInvoice Log"),
                },
                {
                    "type": "doctype",
                    "name": "Jordan eInvoice Request",
                    "label": _("API Request Log"),
                },
            ],
        }
    ]
