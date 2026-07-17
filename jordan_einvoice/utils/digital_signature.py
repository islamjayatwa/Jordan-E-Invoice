"""
Jordan eFatoora — Digital Signature (XAdES-BES).

Signs UBL 2.1 XML invoices using the ISTD-issued X.509 certificate
via XAdES-BES enveloped signature as required by Jordan ISTD specification.

Signing flow:
  1. Compute SHA-256 digest of the invoice XML (canonical form, C14N)
  2. Build SignedInfo referencing that digest
  3. Sign SignedInfo with the RSA private key (SHA-256)
  4. Embed the signature in the invoice's UBLExtensions block
  5. Compute and embed the certificate hash (XAdES signing certificate reference)
"""

import base64
import hashlib
from datetime import datetime, timezone
from typing import Optional

from lxml import etree


DS_NS = "http://www.w3.org/2000/09/xmldsig#"
XADES_NS = "http://uri.etsi.org/01903/v1.3.2#"


def _ds(tag):
    return f"{{{DS_NS}}}{tag}"


def _xades(tag):
    return f"{{{XADES_NS}}}{tag}"


def sign_invoice_xml(xml_bytes: bytes, private_key_pem: str, certificate_pem: str) -> bytes:
    """
    Sign the invoice XML with the ISTD-issued certificate using XAdES-BES.

    Args:
        xml_bytes: The unsigned invoice XML as bytes
        private_key_pem: PEM-encoded RSA private key
        certificate_pem: PEM-encoded X.509 certificate

    Returns:
        Signed XML as bytes
    """
    from cryptography.hazmat.primitives import hashes, serialization
    from cryptography.hazmat.primitives.asymmetric import padding
    from cryptography import x509

    # Parse the XML
    parser = etree.XMLParser(remove_blank_text=False)
    root = etree.fromstring(xml_bytes, parser)

    # Load private key and certificate
    private_key = serialization.load_pem_private_key(
        private_key_pem.encode() if isinstance(private_key_pem, str) else private_key_pem,
        password=None,
    )
    cert = x509.load_pem_x509_certificate(
        certificate_pem.encode() if isinstance(certificate_pem, str) else certificate_pem
    )
    cert_der = cert.public_bytes(serialization.Encoding.DER)
    cert_b64 = base64.b64encode(cert_der).decode()
    cert_digest = base64.b64encode(hashlib.sha256(cert_der).digest()).decode()

    # Compute invoice hash (SHA-256 of the canonical XML, excluding signature placeholder)
    invoice_hash = _compute_invoice_hash(root)

    # Build the Signature element
    sig_elem = _build_signature_element(
        invoice_hash=invoice_hash,
        cert_b64=cert_b64,
        cert_digest=cert_digest,
        cert=cert,
    )

    # Sign the SignedInfo
    signed_info_elem = sig_elem.find(_ds("SignedInfo"))
    signed_info_c14n = _canonicalize(signed_info_elem)
    signature_value = private_key.sign(
        signed_info_c14n,
        padding.PKCS1v15(),
        hashes.SHA256(),
    )
    sig_value_b64 = base64.b64encode(signature_value).decode()

    # Set the SignatureValue
    sig_val_elem = sig_elem.find(_ds("SignatureValue"))
    sig_val_elem.text = sig_value_b64

    # Inject the signature into the XML
    _inject_signature(root, sig_elem)

    return etree.tostring(root, xml_declaration=True, encoding="UTF-8", pretty_print=True)


def _compute_invoice_hash(root) -> str:
    """Compute SHA-256 digest of the invoice XML excluding the signature placeholder."""
    # Remove the signature placeholder for hashing
    EXT_NS = "urn:oasis:names:specification:ubl:schema:xsd:CommonExtensionComponents-2"
    extensions = root.find(f"{{{EXT_NS}}}UBLExtensions")
    temp_root = etree.fromstring(etree.tostring(root))
    # Remove extensions for digest computation
    temp_extensions = temp_root.find(f"{{{EXT_NS}}}UBLExtensions")
    if temp_extensions is not None:
        temp_root.remove(temp_extensions)
    canonical = _canonicalize(temp_root)
    digest = hashlib.sha256(canonical).digest()
    return base64.b64encode(digest).decode()


def _canonicalize(element) -> bytes:
    """Canonicalize an XML element (C14N exclusive)."""
    output = io.BytesIO()
    element.getroottree().write_c14n(output, exclusive=True)
    return output.getvalue()


def _build_signature_element(
    invoice_hash: str,
    cert_b64: str,
    cert_digest: str,
    cert,
) -> etree._Element:
    """Build a complete XAdES-BES Signature element (without SignatureValue yet)."""
    now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    sig = etree.Element(
        _ds("Signature"),
        nsmap={"ds": DS_NS, "xades": XADES_NS},
    )
    sig.set("Id", "signature")

    # SignedInfo
    signed_info = etree.SubElement(sig, _ds("SignedInfo"))
    c14n_method = etree.SubElement(signed_info, _ds("CanonicalizationMethod"))
    c14n_method.set("Algorithm", "http://www.w3.org/TR/2001/REC-xml-c14n-20010315")
    sig_method = etree.SubElement(signed_info, _ds("SignatureMethod"))
    sig_method.set("Algorithm", "http://www.w3.org/2001/04/xmldsig-more#rsa-sha256")

    # Reference to invoice content
    ref = etree.SubElement(signed_info, _ds("Reference"))
    ref.set("Id", "invoiceSignedData")
    ref.set("URI", "")
    transforms = etree.SubElement(ref, _ds("Transforms"))
    transform = etree.SubElement(transforms, _ds("Transform"))
    transform.set("Algorithm", "http://www.w3.org/TR/2001/REC-xml-c14n-20010315")
    digest_method = etree.SubElement(ref, _ds("DigestMethod"))
    digest_method.set("Algorithm", "http://www.w3.org/2001/04/xmlenc#sha256")
    etree.SubElement(ref, _ds("DigestValue")).text = invoice_hash

    # Reference to SignedProperties
    props_ref = etree.SubElement(signed_info, _ds("Reference"))
    props_ref.set("Type", "http://www.w3.org/2000/09/xmldsig#SignatureProperties")
    props_ref.set("URI", "#xadesSignedProperties")
    props_digest_method = etree.SubElement(props_ref, _ds("DigestMethod"))
    props_digest_method.set("Algorithm", "http://www.w3.org/2001/04/xmlenc#sha256")
    etree.SubElement(props_ref, _ds("DigestValue")).text = ""  # filled after QualifyingProperties built

    # SignatureValue placeholder
    etree.SubElement(sig, _ds("SignatureValue")).text = ""

    # KeyInfo
    key_info = etree.SubElement(sig, _ds("KeyInfo"))
    x509_data = etree.SubElement(key_info, _ds("X509Data"))
    etree.SubElement(x509_data, _ds("X509Certificate")).text = cert_b64

    # Object / QualifyingProperties (XAdES-BES)
    obj = etree.SubElement(sig, _ds("Object"))
    qualifying_props = etree.SubElement(obj, _xades("QualifyingProperties"))
    qualifying_props.set("Target", "#signature")
    signed_props = etree.SubElement(qualifying_props, _xades("SignedProperties"))
    signed_props.set("Id", "xadesSignedProperties")
    signed_sig_props = etree.SubElement(signed_props, _xades("SignedSignatureProperties"))
    etree.SubElement(signed_sig_props, _xades("SigningTime")).text = now

    # Signing certificate reference
    signing_cert = etree.SubElement(signed_sig_props, _xades("SigningCertificate"))
    cert_elem = etree.SubElement(signing_cert, _xades("Cert"))
    cert_digest_elem = etree.SubElement(cert_elem, _xades("CertDigest"))
    dm = etree.SubElement(cert_digest_elem, _ds("DigestMethod"))
    dm.set("Algorithm", "http://www.w3.org/2001/04/xmlenc#sha256")
    etree.SubElement(cert_digest_elem, _ds("DigestValue")).text = cert_digest
    issuer_serial = etree.SubElement(cert_elem, _xades("IssuerSerial"))
    etree.SubElement(issuer_serial, _ds("X509IssuerName")).text = cert.issuer.rfc4514_string()
    etree.SubElement(issuer_serial, _ds("X509SerialNumber")).text = str(cert.serial_number)

    return sig


def _inject_signature(root, sig_elem):
    """Replace the signature placeholder in UBLExtensions with the real signature."""
    EXT_NS = "urn:oasis:names:specification:ubl:schema:xsd:CommonExtensionComponents-2"
    DS_NS_local = "http://www.w3.org/2000/09/xmldsig#"

    extensions = root.find(f"{{{EXT_NS}}}UBLExtensions")
    if extensions is None:
        return
    for ext in extensions:
        content = ext.find(f"{{{EXT_NS}}}ExtensionContent")
        if content is not None:
            placeholder = content.find(f"{{{DS_NS_local}}}Signature")
            if placeholder is not None:
                content.remove(placeholder)
                content.append(sig_elem)
                return


# Fix missing import
import io  # noqa: E402 (needed for _canonicalize)
