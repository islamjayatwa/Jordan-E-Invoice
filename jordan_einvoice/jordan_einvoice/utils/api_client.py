"""
Jordan eFatoora — ISTD API Client.

Handles all HTTP communication with the Jordan Income & Sales Tax Department
(ISTD) eFatoora API, including:
  - Authentication (OAuth2 client credentials)
  - Invoice submission (clearance for B2B, reporting for B2C)
  - Invoice cancellation
  - Status polling
  - Health checks
"""

import json
import time
from datetime import datetime, timezone
from typing import Any, Dict, Optional

import frappe
import requests
from frappe import _


class JordanISTDClient:
    """
    HTTP client for the Jordan ISTD eFatoora API.

    Usage:
        settings = frappe.get_single("Jordan eInvoice Settings")
        client = JordanISTDClient(settings)
        response = client.submit_invoice(xml_bytes, uuid)
    """

    TOKEN_ENDPOINT = "/auth/token"
    SUBMIT_ENDPOINT = "/invoices"
    CANCEL_ENDPOINT = "/invoices/{uuid}/cancel"
    STATUS_ENDPOINT = "/invoices/{uuid}"
    HEALTH_ENDPOINT = "/health"

    def __init__(self, settings):
        self.settings = settings
        self.base_url = settings.get_api_endpoint().rstrip("/")
        self._access_token: Optional[str] = None
        self._token_expiry: float = 0

    # ------------------------------------------------------------------
    # Public API methods
    # ------------------------------------------------------------------

    def health_check(self) -> Dict[str, Any]:
        """Check ISTD API availability."""
        return self._request("GET", self.HEALTH_ENDPOINT, authenticated=False)

    def submit_invoice(
        self,
        xml_bytes: bytes,
        uuid: str,
        invoice_log_name: str,
        invoice_type: str = "Standard Tax Invoice",
    ) -> Dict[str, Any]:
        """
        Submit a signed invoice XML to ISTD.

        - Standard Tax Invoice (B2B): clearance endpoint — ISTD validates and clears
        - Simplified Tax Invoice (B2C): reporting endpoint — async reporting
        """
        import base64

        payload = {
            "uuid": uuid,
            "invoiceHash": self._hash_xml(xml_bytes),
            "invoice": base64.b64encode(xml_bytes).decode("utf-8"),
            "invoiceType": self._map_invoice_type(invoice_type),
        }

        endpoint = self.SUBMIT_ENDPOINT
        response = self._request(
            "POST",
            endpoint,
            json_payload=payload,
            invoice_log_name=invoice_log_name,
        )
        return response

    def cancel_invoice(self, uuid: str, reason: str, invoice_log_name: str) -> Dict[str, Any]:
        """Cancel a previously submitted invoice."""
        endpoint = self.CANCEL_ENDPOINT.format(uuid=uuid)
        payload = {"reason": reason}
        return self._request("POST", endpoint, json_payload=payload, invoice_log_name=invoice_log_name)

    def get_invoice_status(self, uuid: str) -> Dict[str, Any]:
        """Poll the status of a previously submitted invoice."""
        endpoint = self.STATUS_ENDPOINT.format(uuid=uuid)
        return self._request("GET", endpoint)

    # ------------------------------------------------------------------
    # Authentication
    # ------------------------------------------------------------------

    def _get_access_token(self) -> str:
        """Retrieve and cache an OAuth2 access token."""
        if self._access_token and time.time() < self._token_expiry - 30:
            return self._access_token

        try:
            response = requests.post(
                f"{self.base_url}{self.TOKEN_ENDPOINT}",
                data={
                    "grant_type": "client_credentials",
                    "client_id": self.settings.client_id,
                    "client_secret": self.settings.get_password("client_secret"),
                },
                timeout=30,
            )
            response.raise_for_status()
            data = response.json()
            self._access_token = data["access_token"]
            expires_in = data.get("expires_in", 3600)
            self._token_expiry = time.time() + expires_in
            return self._access_token
        except requests.RequestException as e:
            frappe.throw(
                _("Failed to authenticate with ISTD API: {0}").format(str(e)),
                title=_("Authentication Error"),
            )

    # ------------------------------------------------------------------
    # HTTP transport
    # ------------------------------------------------------------------

    def _request(
        self,
        method: str,
        endpoint: str,
        json_payload: Optional[Dict] = None,
        authenticated: bool = True,
        invoice_log_name: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Execute an HTTP request and return the parsed JSON response."""
        url = f"{self.base_url}{endpoint}"
        headers = {
            "Content-Type": "application/json",
            "Accept": "application/json",
        }
        if authenticated:
            token = self._get_access_token()
            headers["Authorization"] = f"Bearer {token}"

        start_time = time.time()
        request_timestamp = datetime.now(timezone.utc)
        response = None
        error_traceback = None

        try:
            resp = requests.request(
                method=method,
                url=url,
                headers=headers,
                json=json_payload,
                timeout=60,
            )
            duration_ms = int((time.time() - start_time) * 1000)
            response_body = resp.text

            # Log the raw API request
            if invoice_log_name:
                self._log_request(
                    log_name=invoice_log_name,
                    method=method,
                    endpoint=url,
                    request_headers=json.dumps(dict(headers), indent=2),
                    request_body=json.dumps(json_payload, indent=2) if json_payload else "",
                    status_code=resp.status_code,
                    response_body=response_body,
                    request_timestamp=request_timestamp,
                    duration_ms=duration_ms,
                )

            resp.raise_for_status()
            try:
                return resp.json()
            except ValueError:
                return {"raw": response_body, "status_code": resp.status_code}

        except requests.HTTPError as e:
            error_traceback = str(e)
            if invoice_log_name and response:
                self._log_request(
                    log_name=invoice_log_name,
                    method=method,
                    endpoint=url,
                    request_headers=json.dumps(dict(headers), indent=2),
                    request_body=json.dumps(json_payload, indent=2) if json_payload else "",
                    status_code=getattr(e.response, "status_code", 0),
                    response_body=getattr(e.response, "text", ""),
                    request_timestamp=request_timestamp,
                    duration_ms=int((time.time() - start_time) * 1000),
                    error_traceback=error_traceback,
                )
            resp_json = {}
            if e.response is not None:
                try:
                    resp_json = e.response.json()
                except ValueError:
                    resp_json = {"raw": e.response.text}
            frappe.log_error(
                title="Jordan eFatoora API Error",
                message=f"HTTP {e.response.status_code if e.response else 'N/A'}: {json.dumps(resp_json, indent=2)}",
            )
            raise

        except requests.RequestException as e:
            frappe.log_error(title="Jordan eFatoora Network Error", message=str(e))
            raise

    def _log_request(
        self,
        log_name: str,
        method: str,
        endpoint: str,
        request_headers: str,
        request_body: str,
        status_code: int,
        response_body: str,
        request_timestamp,
        duration_ms: int,
        error_traceback: Optional[str] = None,
    ):
        """Create a Jordan eInvoice Request record for audit trail."""
        try:
            req_doc = frappe.new_doc("Jordan eInvoice Request")
            req_doc.log_reference = log_name
            req_doc.request_timestamp = request_timestamp.strftime("%Y-%m-%d %H:%M:%S")
            req_doc.endpoint = endpoint
            req_doc.http_method = method
            req_doc.request_headers = request_headers
            req_doc.request_body = request_body
            req_doc.response_status_code = status_code
            req_doc.response_body = response_body
            req_doc.response_timestamp = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")
            req_doc.duration_ms = duration_ms
            if error_traceback:
                req_doc.error_traceback = error_traceback
            req_doc.insert(ignore_permissions=True)
        except Exception:
            pass  # Never let request logging crash the main flow

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------

    @staticmethod
    def _hash_xml(xml_bytes: bytes) -> str:
        """Return base64-encoded SHA-256 hash of the XML bytes."""
        import base64
        import hashlib

        return base64.b64encode(hashlib.sha256(xml_bytes).digest()).decode()

    @staticmethod
    def _map_invoice_type(invoice_type: str) -> str:
        """Map ERPNext invoice type to ISTD API invoice type code."""
        mapping = {
            "Standard Tax Invoice": "TAX_INVOICE",
            "Simplified Tax Invoice": "SIMPLIFIED_TAX_INVOICE",
            "Credit Note": "CREDIT_NOTE",
            "Debit Note": "DEBIT_NOTE",
        }
        return mapping.get(invoice_type, "TAX_INVOICE")
