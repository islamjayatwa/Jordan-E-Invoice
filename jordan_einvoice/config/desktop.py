"""Desktop configuration — module card for the Jordan eFatoora workspace."""

from frappe import _


def get_data():
    return [
        {
            "module_name": "Jordan eFatoora",
            "color": "#1A6BBF",
            "icon": "octicon octicon-file-text",
            "type": "module",
            "label": _("Jordan eFatoora"),
        }
    ]
