"""
Jordan eFatoora — QR Code generator.

Generates a QR code containing TLV (Tag-Length-Value) encoded invoice data
as specified in the Jordan ISTD eFatoora technical documentation.

TLV Tags:
  1 = Seller name
  2 = Seller VAT/TRN number
  3 = Invoice date & time (ISO 8601)
  4 = Invoice total (with VAT)
  5 = VAT total
  6 = Invoice UUID
  7 = Invoice hash (SHA-256)
"""

import base64
import io
import struct


def _encode_tlv_field(tag: int, value: str) -> bytes:
    """Encode a single TLV field."""
    value_bytes = value.encode("utf-8")
    return struct.pack("BB", tag, len(value_bytes)) + value_bytes


def build_qr_tlv(
    seller_name: str,
    vat_number: str,
    invoice_datetime: str,
    total_with_vat: str,
    vat_amount: str,
    uuid: str,
    invoice_hash: str = "",
) -> str:
    """
    Build the TLV-encoded QR data string (base64-encoded).

    Returns a base64-encoded string suitable for encoding in a QR code.
    """
    tlv = b""
    tlv += _encode_tlv_field(1, seller_name)
    tlv += _encode_tlv_field(2, vat_number)
    tlv += _encode_tlv_field(3, invoice_datetime)
    tlv += _encode_tlv_field(4, total_with_vat)
    tlv += _encode_tlv_field(5, vat_amount)
    tlv += _encode_tlv_field(6, uuid)
    if invoice_hash:
        tlv += _encode_tlv_field(7, invoice_hash)
    return base64.b64encode(tlv).decode("utf-8")


def generate_qr_code_image(qr_data: str, box_size: int = 10, border: int = 4) -> bytes:
    """
    Generate a QR code PNG image from the base64 TLV data.

    Args:
        qr_data: base64-encoded TLV string
        box_size: pixel size of each QR box
        border: QR quiet zone size in boxes

    Returns:
        PNG image as bytes
    """
    import qrcode
    from qrcode.constants import ERROR_CORRECT_M

    qr = qrcode.QRCode(
        version=None,
        error_correction=ERROR_CORRECT_M,
        box_size=box_size,
        border=border,
    )
    qr.add_data(qr_data)
    qr.make(fit=True)
    img = qr.make_image(fill_color="black", back_color="white")
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


def generate_qr_code_svg(qr_data: str) -> str:
    """
    Generate a QR code as an SVG string (for embedding in HTML/PDF).
    """
    import qrcode
    import qrcode.image.svg as svg_image
    from qrcode.constants import ERROR_CORRECT_M

    factory = svg_image.SvgPathImage
    qr = qrcode.QRCode(
        version=None,
        error_correction=ERROR_CORRECT_M,
        box_size=10,
        border=4,
        image_factory=factory,
    )
    qr.add_data(qr_data)
    qr.make(fit=True)
    img = qr.make_image()
    buf = io.BytesIO()
    img.save(buf)
    return buf.getvalue().decode("utf-8")


def save_qr_code_to_file(invoice_name: str, qr_data: str) -> str:
    """
    Save QR code PNG to Frappe file system and return the file URL.
    """
    import frappe

    png_bytes = generate_qr_code_image(qr_data)
    filename = f"qr_{invoice_name}.png"

    file_doc = frappe.get_doc(
        {
            "doctype": "File",
            "file_name": filename,
            "content": png_bytes,
            "is_private": 0,
            "attached_to_doctype": "Sales Invoice",
            "attached_to_name": invoice_name,
        }
    )
    file_doc.save(ignore_permissions=True)
    return file_doc.file_url
