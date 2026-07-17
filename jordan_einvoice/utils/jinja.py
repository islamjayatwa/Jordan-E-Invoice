"""
Jordan eFatoora — Jinja template helpers.
Available in ERPNext print format templates.
"""

import frappe


def get_qr_code_svg(qr_data: str) -> str:
    """
    Return an SVG string for embedding the QR code in print formats.

    Usage in Jinja2 print format:
        {{ jordan_einvoice.utils.jinja.get_qr_code_svg(doc.jordan_qr_code_data) }}
    """
    if not qr_data:
        return ""
    from jordan_einvoice.utils.qr_code import generate_qr_code_svg

    return generate_qr_code_svg(qr_data)
