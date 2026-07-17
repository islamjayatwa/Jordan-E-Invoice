# Software Requirements Specification (SRS)
## Jordan eFatoora — ERPNext e-Invoice Integration

**Document Version:** 1.0.0
**Date:** 2024-01-01
**Prepared By:** Development Team
**Status:** Approved

---

## Table of Contents

1. [Introduction](#1-introduction)
2. [Overall Description](#2-overall-description)
3. [Regulatory Context — Jordan eFatoora](#3-regulatory-context--jordan-efatoora)
4. [Stakeholders](#4-stakeholders)
5. [Functional Requirements](#5-functional-requirements)
6. [Non-Functional Requirements](#6-non-functional-requirements)
7. [System Interfaces](#7-system-interfaces)
8. [Data Requirements](#8-data-requirements)
9. [Security Requirements](#9-security-requirements)
10. [Compliance Requirements](#10-compliance-requirements)
11. [Constraints & Assumptions](#11-constraints--assumptions)
12. [Use Cases](#12-use-cases)
13. [Acceptance Criteria](#13-acceptance-criteria)
14. [Glossary](#14-glossary)

---

## 1. Introduction

### 1.1 Purpose

This Software Requirements Specification (SRS) defines the functional and non-functional requirements for the **Jordan eFatoora** Frappe/ERPNext integration app. The app automates electronic invoice (e-invoice) generation, digital signing, and submission to the **Jordan Income & Sales Tax Department (ISTD)** eFatoora platform in compliance with Jordanian tax law.

### 1.2 Scope

The Jordan eFatoora app:

- Intercepts Sales Invoice and POS Invoice submission events in ERPNext.
- Generates compliant **UBL 2.1 XML** invoices per ISTD technical specification.
- Signs invoices using **XAdES-BES** with the taxpayer's ISTD-issued X.509 certificate.
- Embeds a **TLV-encoded QR code** on every invoice.
- Submits invoices to the ISTD eFatoora REST API (clearance for B2B, reporting for B2C).
- Maintains a full audit trail of all submissions, responses, and errors.
- Provides retry, cancellation, and status synchronisation mechanisms.

Out of scope: payroll, inventory, fixed assets, or any non-invoice ERPNext modules.

### 1.3 Definitions

See [Section 14 — Glossary](#14-glossary).

### 1.4 References

| Reference | Document |
|---|---|
| [1] | Jordan ISTD eFatoora Technical Specifications v1.x |
| [2] | OASIS UBL 2.1 Specification (ISO/IEC 19845:2015) |
| [3] | ETSI EN 319 132-1 (XAdES digital signatures) |
| [4] | Jordan Sales Tax Law No. 29 of 2009 (as amended) |
| [5] | Jordan Income Tax Law No. 34 of 2014 (as amended) |
| [6] | Ministerial Decision on Electronic Invoicing |
| [7] | Frappe Framework v14/v15 Developer Documentation |
| [8] | ERPNext v14/v15 Documentation |
| [9] | ISO 8601 — Date and time representation |
| [10] | RFC 4122 — UUID standard |

---

## 2. Overall Description

### 2.1 Product Perspective

The Jordan eFatoora app is a **Frappe app** installed on top of Frappe Framework v14/v15 and ERPNext v14/v15. It does not replace or fork ERPNext; it extends it via:

- **Doc events** (hooks on Sales Invoice and POS Invoice submit/cancel)
- **Custom fields** on relevant doctypes
- **Singleton settings** DocType for ISTD credentials
- **Log doctypes** for audit trail
- **Scheduled tasks** for retries and status sync
- **Client-side JS** for UI action buttons

### 2.2 Product Functions (Summary)

| ID | Function |
|---|---|
| F-01 | UBL 2.1 XML invoice generation |
| F-02 | XAdES-BES XML digital signature |
| F-03 | TLV QR code generation and embedding |
| F-04 | ISTD API authentication (OAuth2) |
| F-05 | Invoice submission (clearance / reporting) |
| F-06 | Invoice cancellation |
| F-07 | Submission status polling |
| F-08 | Failed submission retry |
| F-09 | Audit trail (eInvoice Log + API Request Log) |
| F-10 | Multi-company support |
| F-11 | Sandbox/production environment switching |
| F-12 | Credit note and debit note handling |

### 2.3 User Classes

| User Class | Description |
|---|---|
| **Accounts User** | Creates and submits invoices; sees eInvoice status |
| **Accounts Manager** | Manages settings, reviews logs, triggers retries |
| **System Manager** | Installs app, configures certificates, manages secrets |
| **ISTD Auditor** | (External) accesses submitted data on ISTD portal |

### 2.4 Operating Environment

- **Server OS:** Linux (Ubuntu 20.04+ / CentOS 8+)
- **Python:** 3.10+
- **Database:** MariaDB 10.6+ or PostgreSQL 12+
- **Browser:** Chrome 90+, Firefox 90+, Edge 90+ (for ERPNext UI)
- **Network:** Outbound HTTPS to `efatura.istd.gov.jo` (port 443)

---

## 3. Regulatory Context — Jordan eFatoora

### 3.1 Legal Basis

Jordan's e-invoicing mandate is governed by:

- **Income Tax Law No. 34 of 2014** (as amended) — establishes tax obligations
- **Sales Tax Law No. 29 of 2009** (as amended) — governs VAT (16% standard rate)
- **Ministerial Decision on eFatoora** — mandates electronic invoice submission

### 3.2 Mandatory Invoice Types

| Type | Code | Scenario |
|---|---|---|
| Standard Tax Invoice | 388 | B2B transactions; requires clearance by ISTD before delivery |
| Simplified Tax Invoice | 388 | B2C transactions; reported to ISTD within 24 hours |
| Credit Note | 381 | Issued to reverse/correct a previously submitted invoice |
| Debit Note | 383 | Issued to increase the value of a previously submitted invoice |

### 3.3 Required Invoice Fields (Jordan ISTD)

The following fields are **mandatory** in every submitted invoice XML:

| Field | Source |
|---|---|
| Invoice UUID (RFC 4122) | Generated by the app |
| Invoice serial number | ERPNext invoice name |
| Invoice issue date and time | ERPNext posting date + UTC time |
| Invoice type code | Mapped from Jordan invoice type |
| Seller name (Arabic + English) | ERPNext Company |
| Seller TRN (15 digits) | Jordan eInvoice Settings |
| Seller address (street, city, country code "JO") | Company address |
| Buyer name | Customer master |
| Buyer TRN (B2B only) | Customer master |
| Buyer address (B2B only) | Customer address |
| Line items (description, qty, unit price, total) | Invoice items |
| Tax category (S/Z/E) and rate | Tax template |
| Tax total per category | Computed |
| Invoice total (ex-VAT) | Invoice net_total |
| Invoice total (incl. VAT) | Invoice grand_total |
| Currency code (JOD) | Invoice currency |
| QR code (TLV encoded) | Generated by app |
| Digital signature (XAdES-BES) | Generated by app |

### 3.4 TLV QR Code Structure

The QR code encodes TLV fields in the following order:

| Tag | Field | Max Length |
|---|---|---|
| 1 | Seller name | 1,000 chars |
| 2 | Seller TRN | 15 digits |
| 3 | Invoice date/time (ISO 8601) | 20 chars |
| 4 | Invoice total (with VAT) | Decimal |
| 5 | VAT total | Decimal |
| 6 | Invoice UUID | 36 chars |
| 7 | Invoice hash (SHA-256, base64) | 44 chars |

The concatenated TLV bytes are then base64-encoded and encoded in the QR code using error correction level M.

### 3.5 Digital Signature Requirements

- Algorithm: **RSA with SHA-256** (RS256)
- Format: **XAdES-BES** (enveloped, within UBLExtensions)
- Certificate: X.509 v3, issued by ISTD-approved CA
- Timestamp: UTC, ISO 8601
- Certificate reference: SHA-256 digest of DER-encoded certificate

### 3.6 VAT Rates (Jordan)

| Category | Rate |
|---|---|
| Standard | 16% |
| Zero-rated | 0% |
| Exempt | Exempt (no VAT) |
| Special (luxury, tobacco, etc.) | Per regulation |

### 3.7 Submission Deadlines

| Invoice Type | Submission Deadline |
|---|---|
| Standard Tax Invoice | Before delivery to buyer (clearance required) |
| Simplified Tax Invoice | Within 24 hours of issuance |
| Credit / Debit Note | Within 24 hours of issuance |

---

## 4. Stakeholders

| Stakeholder | Role | Interest |
|---|---|---|
| Taxpayer Company | System owner | Compliance, avoiding penalties |
| Accounts Department | Primary user | Efficient invoicing workflow |
| IT / System Admin | Deployer | Stability, security |
| Jordan ISTD | Regulator | Compliance, tax collection |
| External Auditors | Reviewer | Audit trail, data integrity |
| ERPNext Community | Ecosystem | Reusable open-source app |

---

## 5. Functional Requirements

### 5.1 Settings Management

| ID | Requirement | Priority |
|---|---|---|
| FR-S01 | The system SHALL provide a single-instance "Jordan eInvoice Settings" DocType accessible to System Manager. | MUST |
| FR-S02 | The settings SHALL support two environments: Sandbox and Production, with separate API endpoint fields. | MUST |
| FR-S03 | The settings SHALL store ISTD Client ID and Client Secret securely (encrypted at rest using Frappe's password field). | MUST |
| FR-S04 | The settings SHALL store the taxpayer's X.509 certificate (PEM) and private key (PEM, encrypted). | MUST |
| FR-S05 | The settings SHALL automatically parse and display the certificate expiry date when a certificate is saved. | SHOULD |
| FR-S06 | The settings SHALL include a "Test Connection" button that validates ISTD API reachability. | MUST |
| FR-S07 | The settings SHALL support per-company configuration. | SHOULD |
| FR-S08 | The settings SHALL allow enabling/disabling auto-submission independently for B2B and B2C invoices. | MUST |

### 5.2 UBL 2.1 XML Generation

| ID | Requirement | Priority |
|---|---|---|
| FR-X01 | The system SHALL generate invoice XML conforming to OASIS UBL 2.1 schema. | MUST |
| FR-X02 | The XML SHALL include all mandatory fields defined in Section 3.3. | MUST |
| FR-X03 | The XML SHALL be generated with UTF-8 encoding and a valid XML declaration. | MUST |
| FR-X04 | All monetary amounts SHALL use exactly 2 decimal places; quantities SHALL use 4 decimal places. | MUST |
| FR-X05 | The XML SHALL include the UBLExtensions block as a placeholder for the digital signature. | MUST |
| FR-X06 | Credit notes SHALL reference the original invoice UUID in BillingReference/InvoiceDocumentReference. | MUST |
| FR-X07 | The XML SHALL support both Standard (InvoiceTypeCode 388) and return invoice types (381, 383). | MUST |
| FR-X08 | The system SHALL produce a separate XML document per invoice (not batched). | MUST |
| FR-X09 | All Arabic text fields (company name, item descriptions if applicable) SHALL be preserved as UTF-8. | MUST |

### 5.3 Digital Signature

| ID | Requirement | Priority |
|---|---|---|
| FR-DS01 | The system SHALL sign invoices using XAdES-BES format with enveloped signature. | MUST |
| FR-DS02 | The signature SHALL use RSA-SHA256 as the signature algorithm. | MUST |
| FR-DS03 | The signature SHALL include the signing certificate in the KeyInfo element. | MUST |
| FR-DS04 | The signature SHALL include XAdES SignedProperties with signing time and certificate reference. | MUST |
| FR-DS05 | The system SHALL reject signing if the private key does not match the certificate. | MUST |
| FR-DS06 | The system SHALL alert if the certificate has expired before attempting to sign. | SHOULD |
| FR-DS07 | Signing SHALL be skipped gracefully (unsigned submission) in sandbox environments if no certificate is configured. | MAY |

### 5.4 QR Code Generation

| ID | Requirement | Priority |
|---|---|---|
| FR-QR01 | The system SHALL generate a QR code per invoice containing TLV-encoded data as per Section 3.4. | MUST |
| FR-QR02 | The QR code SHALL use error correction level M (ISO/IEC 18004). | MUST |
| FR-QR03 | The QR code image SHALL be saved as a PNG file attached to the Sales Invoice record in ERPNext. | MUST |
| FR-QR04 | The QR code SHALL be available as an SVG for embedding in print formats. | SHOULD |
| FR-QR05 | The QR code data (base64 TLV) SHALL be stored in the Jordan eInvoice Log for audit purposes. | MUST |

### 5.5 ISTD API Integration

| ID | Requirement | Priority |
|---|---|---|
| FR-API01 | The system SHALL authenticate with ISTD using OAuth2 client credentials flow. | MUST |
| FR-API02 | Access tokens SHALL be cached and refreshed automatically before expiry. | MUST |
| FR-API03 | The system SHALL submit Standard Tax Invoices via the ISTD clearance endpoint. | MUST |
| FR-API04 | The system SHALL submit Simplified Tax Invoices via the ISTD reporting endpoint. | MUST |
| FR-API05 | The system SHALL handle HTTP 4xx errors by parsing the ISTD error response body and logging it. | MUST |
| FR-API06 | The system SHALL handle HTTP 5xx errors with a retry-eligible failure. | MUST |
| FR-API07 | API calls SHALL have a 60-second request timeout. | MUST |
| FR-API08 | Every API call SHALL be logged in Jordan eInvoice Request with request body, response body, status code, and duration. | MUST |

### 5.6 Invoice Submission Lifecycle

| ID | Requirement | Priority |
|---|---|---|
| FR-L01 | On Sales Invoice submit, the system SHALL automatically trigger eInvoice submission if enabled in settings. | MUST |
| FR-L02 | A failed eInvoice submission SHALL NOT prevent the Sales Invoice from being submitted in ERPNext; it SHALL be recorded as a failed eInvoice log. | MUST |
| FR-L03 | On Sales Invoice cancel, if an eInvoice was submitted, the system SHALL call the ISTD cancellation API. | MUST |
| FR-L04 | Each invoice SHALL have exactly one Jordan eInvoice Log record. | MUST |
| FR-L05 | The system SHALL update the Jordan eInvoice Status field on the Sales Invoice upon completion. | MUST |
| FR-L06 | Return invoices (is_return=True) SHALL be classified as Credit Notes automatically. | MUST |
| FR-L07 | The system SHALL expose a "Submit eInvoice" button on the Sales Invoice form for manual trigger. | MUST |
| FR-L08 | The system SHALL expose a "Download XML" action to download the signed XML from any invoice. | SHOULD |

### 5.7 Retry and Status Sync

| ID | Requirement | Priority |
|---|---|---|
| FR-R01 | The system SHALL automatically retry failed eInvoice submissions once per day via scheduler. | MUST |
| FR-R02 | Retries SHALL stop after reaching the configurable maximum attempt count (default: 3). | MUST |
| FR-R03 | The system SHALL poll ISTD hourly for status updates on Pending invoices. | SHOULD |
| FR-R04 | The system SHALL allow manual retry from the Jordan eInvoice Log. | MUST |

### 5.8 Audit Trail

| ID | Requirement | Priority |
|---|---|---|
| FR-AT01 | Every invoice submission attempt SHALL create a Jordan eInvoice Log record. | MUST |
| FR-AT02 | Every ISTD API call SHALL create a Jordan eInvoice Request record linked to the log. | MUST |
| FR-AT03 | The raw signed XML SHALL be stored in the log. | MUST |
| FR-AT04 | The log SHALL be readable by Accounts User but only writable/deletable by System Manager. | MUST |
| FR-AT05 | eInvoice Log records SHALL NOT be deletable by normal users. | MUST |

---

## 6. Non-Functional Requirements

### 6.1 Performance

| ID | Requirement |
|---|---|
| NFR-P01 | XML generation SHALL complete within 1 second for invoices with up to 500 line items. |
| NFR-P02 | Digital signing SHALL complete within 2 seconds. |
| NFR-P03 | QR code generation SHALL complete within 500 milliseconds. |
| NFR-P04 | The total time from invoice submit to ISTD API response SHALL not cause the ERPNext form to timeout (< 30 seconds, target < 10 seconds). |
| NFR-P05 | Scheduled tasks SHALL not process more than 50 failed invoices per daily run to prevent server overload. |

### 6.2 Reliability

| ID | Requirement |
|---|---|
| NFR-R01 | A failure in eInvoice submission SHALL NOT roll back the ERPNext Sales Invoice. The invoice is saved; the eInvoice is retried. |
| NFR-R02 | The app SHALL handle ISTD API downtime gracefully by recording the failure and scheduling a retry. |
| NFR-R03 | The app SHALL not crash the ERPNext process under any circumstances (all exceptions are caught and logged). |

### 6.3 Security

| ID | Requirement |
|---|---|
| NFR-S01 | Private keys SHALL never be logged, displayed in plaintext, or transmitted outside the signing process. |
| NFR-S02 | Client secrets SHALL be stored using Frappe's encrypted Password field type. |
| NFR-S03 | API request logs SHALL redact the Authorization header value. |
| NFR-S04 | Only System Manager role can view/edit Jordan eInvoice Settings. |
| NFR-S05 | eInvoice XMLs SHALL be stored as non-public files in Frappe's file system. |

### 6.4 Maintainability

| ID | Requirement |
|---|---|
| NFR-M01 | The app SHALL be installable and uninstallable cleanly without leaving database artifacts. |
| NFR-M02 | All custom fields SHALL be identified by module="Jordan eFatoora" for clean removal. |
| NFR-M03 | The OpenAPI schema used by ISTD SHALL be abstracted in `api_client.py` so endpoint changes affect only one file. |
| NFR-M04 | All ISTD-specific XML logic SHALL reside in `xml_generator.py` and be unit-testable independently. |

### 6.5 Compatibility

| ID | Requirement |
|---|---|
| NFR-C01 | The app SHALL support Frappe v14 and v15. |
| NFR-C02 | The app SHALL support ERPNext v14 and v15. |
| NFR-C03 | The app SHALL support MariaDB 10.6+ and PostgreSQL 12+. |
| NFR-C04 | The app SHALL not conflict with other commonly installed Frappe apps (HRMS, CRM, etc.). |

### 6.6 Internationalisation

| ID | Requirement |
|---|---|
| NFR-I01 | All user-facing strings SHALL use Frappe's `_()` translation wrapper. |
| NFR-I02 | The app SHALL ship with an English translation file. |
| NFR-I03 | Arabic company names and addresses SHALL be supported in UTF-8 throughout the XML pipeline. |

---

## 7. System Interfaces

### 7.1 ISTD eFatoora REST API

| Property | Value |
|---|---|
| **Protocol** | HTTPS (TLS 1.2+) |
| **Auth** | OAuth2 Client Credentials (Bearer token) |
| **Content-Type** | `application/json` |
| **Invoice Payload** | Base64-encoded signed UBL 2.1 XML |
| **Production Base URL** | `https://efatura.istd.gov.jo/api/v1` |
| **Sandbox Base URL** | `https://sandbox.efatura.istd.gov.jo/api/v1` |

Key endpoints:

| Endpoint | Method | Purpose |
|---|---|---|
| `/auth/token` | POST | Obtain OAuth2 access token |
| `/invoices` | POST | Submit (clear or report) invoice |
| `/invoices/{uuid}` | GET | Get invoice status |
| `/invoices/{uuid}/cancel` | POST | Cancel submitted invoice |
| `/health` | GET | API health check |

### 7.2 ERPNext Internal Interfaces

| Interface | Mechanism |
|---|---|
| Sales Invoice submit | `doc_events["Sales Invoice"]["on_submit"]` hook |
| Sales Invoice cancel | `doc_events["Sales Invoice"]["on_cancel"]` hook |
| POS Invoice submit/cancel | Same pattern |
| Custom fields | Created via `create_custom_fields()` on install |
| File storage | Frappe File DocType (`frappe.get_doc("File", ...)`) |
| Email notification | `frappe.sendmail()` |
| Error logging | `frappe.log_error()` |
| Translations | `frappe._()` |

---

## 8. Data Requirements

### 8.1 Jordan eInvoice Settings

Singleton document. Stores ISTD credentials, certificate, and submission preferences. See DocType JSON for full field list.

### 8.2 Jordan eInvoice Log

One record per invoice submission attempt. Key fields:

| Field | Type | Description |
|---|---|---|
| reference_doctype | Link | Sales Invoice / POS Invoice |
| reference_name | Dynamic Link | Invoice name |
| uuid | Data | ISTD invoice UUID |
| irn | Data | ISTD Invoice Reference Number |
| status | Select | Pending / Submitted / Rejected / Cancelled / Failed |
| xml_content | Long Text | Raw UBL XML |
| signed_xml_content | Long Text | Signed UBL XML |
| qr_code_data | Small Text | Base64 TLV |
| error_message | Long Text | Python traceback on failure |
| retry_count | Int | Number of retry attempts |

### 8.3 Jordan eInvoice Request

One record per ISTD API call. Links to Jordan eInvoice Log.

### 8.4 Custom Fields Added to Existing DocTypes

| DocType | Field | Purpose |
|---|---|---|
| Sales Invoice | `jordan_einvoice_uuid` | ISTD UUID |
| Sales Invoice | `jordan_einvoice_status` | Displayed status |
| Sales Invoice | `jordan_irn` | ISTD IRN |
| Sales Invoice | `jordan_qr_code` | QR image (Attach Image) |
| Sales Invoice | `jordan_invoice_type` | B2B/B2C/Credit/Debit |
| Sales Invoice | `jordan_einvoice_xml` | Raw XML (hidden) |
| Sales Invoice | `jordan_einvoice_submission_date` | Datetime of ISTD submission |
| POS Invoice | (subset of above) | — |
| Customer | `jordan_tax_number` | TRN |
| Customer | `jordan_national_id` | National ID / CR number |
| Company | `jordan_tax_number` | TRN |
| Company | `jordan_commercial_registration` | CR number |

---

## 9. Security Requirements

| ID | Requirement |
|---|---|
| SEC-01 | All communication with ISTD SHALL use TLS 1.2 or higher. |
| SEC-02 | The private key SHALL only be loaded into memory during the signing operation and immediately dereferenced. |
| SEC-03 | Client Secret and Private Key SHALL be stored using Frappe's encrypted `Password` field type (AES-256). |
| SEC-04 | The `jordan_einvoice_xml` field SHALL be marked as non-printable and hidden by default. |
| SEC-05 | The Jordan eInvoice Settings DocType SHALL restrict write access to System Manager. |
| SEC-06 | Authorization Bearer tokens SHALL NOT appear in Jordan eInvoice Request logs. |
| SEC-07 | The app SHALL validate that the submitting user has `submit` permission on the Sales Invoice before calling the API. |
| SEC-08 | All XML output SHALL be escaped; no raw user input SHALL be injected into the XML without lxml escaping. |

---

## 10. Compliance Requirements

| ID | Requirement | Reference |
|---|---|---|
| COMP-01 | Invoices SHALL include all fields mandated by the Jordan ISTD eFatoora technical specification. | [1] |
| COMP-02 | Invoice XML SHALL validate against the OASIS UBL 2.1 XSD schema. | [2] |
| COMP-03 | Digital signatures SHALL conform to XAdES-BES (ETSI EN 319 132-1). | [3] |
| COMP-04 | Standard Tax Invoices SHALL be cleared by ISTD before being considered valid for VAT purposes. | [6] |
| COMP-05 | Simplified Tax Invoices SHALL be reported within 24 hours of issuance. | [6] |
| COMP-06 | The QR code SHALL encode all required TLV fields and be scannable at 2.5 cm × 2.5 cm minimum size. | [1] |
| COMP-07 | UUID generation SHALL conform to RFC 4122 version 4 (random). | [10] |
| COMP-08 | Cancelled invoices SHALL be reported to ISTD via the cancellation API. | [6] |
| COMP-09 | All submitted invoice records SHALL be retained for a minimum of 5 years per Jordanian tax law. | [4][5] |
| COMP-10 | The taxpayer TRN in the XML SHALL match the registered TRN in the ISTD system exactly. | [1] |

---

## 11. Constraints & Assumptions

### 11.1 Constraints

- The app requires an active ISTD eFatoora developer registration.
- Internet access to ISTD servers is required from the ERPNext server.
- An ISTD-issued X.509 certificate must be obtained before production use.
- The VAT standard rate is 16%; any rate change by ISTD requires app configuration update.
- The app does not handle batch invoice submission (one XML per API call).

### 11.2 Assumptions

- The ERPNext instance has a correctly configured Chart of Accounts with tax accounts.
- Customers and items in ERPNext are correctly set up with tax templates.
- The system clock on the ERPNext server is synchronized (NTP) to within 5 minutes of UTC.
- The ISTD API specification does not change without a versioned notice period.
- The taxpayer has completed ISTD onboarding and received sandbox credentials before testing.

---

## 12. Use Cases

### UC-01: Submit Standard Tax Invoice (B2B)

**Actor:** Accounts User (trigger), System (automated)
**Preconditions:** Settings configured, customer TRN set, invoice posted
**Flow:**
1. User submits Sales Invoice in ERPNext.
2. Hook fires `on_sales_invoice_submit`.
3. System generates UBL 2.1 XML.
4. System signs XML with ISTD certificate.
5. System generates TLV QR code and attaches PNG.
6. System submits to ISTD clearance endpoint.
7. ISTD returns cleared status + IRN.
8. System updates invoice fields (UUID, status=Submitted, IRN, QR).
9. System creates Jordan eInvoice Log (Submitted).
10. User sees green "Submitted" badge on invoice form.

**Alternate — ISTD Rejection:**
- 7a. ISTD returns 4xx rejection with error reason.
- 7b. System records log as Failed with error details.
- 7c. User sees orange badge and warning toast.
- 7d. User corrects data issue and retries.

### UC-02: Submit Simplified Tax Invoice (B2C / POS)

Same as UC-01 but uses reporting (async) endpoint. UUID assigned; status set to Pending until polling confirms.

### UC-03: Retry Failed Submission

**Actor:** Scheduler (automatic) or Accounts Manager (manual)
**Flow:**
1. Scheduler runs `retry_failed_submissions` daily.
2. Finds logs with status=Failed and retry_count < max.
3. Re-runs the full submission pipeline for each.
4. Increments retry_count on each attempt.

### UC-04: Cancel Invoice

**Actor:** Accounts User
**Flow:**
1. User cancels a submitted Sales Invoice in ERPNext.
2. Hook fires `on_sales_invoice_cancel`.
3. System calls ISTD cancellation API with the invoice UUID.
4. System updates Jordan eInvoice Log status to Cancelled.
5. System updates Sales Invoice field to Cancelled.

### UC-05: Configure Settings

**Actor:** System Manager
**Flow:**
1. Opens Jordan eInvoice Settings.
2. Selects Sandbox environment.
3. Enters ISTD Client ID, Client Secret, TRN.
4. Pastes X.509 certificate and private key in PEM format.
5. Selects Company, enters Arabic company name.
6. Clicks Test Connection — receives success message.
7. Switches to Production when ready.

---

## 13. Acceptance Criteria

| ID | Criterion | Pass Condition |
|---|---|---|
| AC-01 | XML Schema Validation | Generated XML validates against UBL 2.1 Invoice XSD with zero errors |
| AC-02 | QR Code Scannability | QR code decoded by standard mobile scanner returns correct TLV fields |
| AC-03 | Signature Validity | Signed XML verified by `xmlsec1` and ISTD sandbox validator |
| AC-04 | Sandbox Submission | Invoice submitted to ISTD sandbox returns HTTP 200 with valid IRN |
| AC-05 | Credit Note Reference | Credit note XML includes correct BillingReference to original invoice |
| AC-06 | Failed Submission Safety | Failing ISTD call does not prevent Sales Invoice from saving |
| AC-07 | Retry Logic | Failed invoice retried automatically on next daily scheduler run |
| AC-08 | Cancellation | Cancelled invoice sends DELETE/cancel to ISTD and logs result |
| AC-09 | Audit Trail | Every submission creates a Jordan eInvoice Log with XML and response |
| AC-10 | TRN Validation | Settings save fails if TRN contains non-digit characters |
| AC-11 | Certificate Parsing | Certificate expiry date auto-populated from PEM on settings save |
| AC-12 | Clean Install | App installs and uninstalls without leaving orphan custom fields |
| AC-13 | Multi-Company | Each company's invoices use the correct TRN from settings |
| AC-14 | POS Invoice | Simplified invoice submitted automatically on POS Invoice submit |

---

## 14. Glossary

| Term | Definition |
|---|---|
| **eFatoora** | Jordan ISTD's electronic invoicing platform |
| **ISTD** | Income & Sales Tax Department — Jordan's tax authority |
| **TRN** | Tax Registration Number — 15-digit taxpayer ID issued by ISTD |
| **UBL** | Universal Business Language — OASIS XML invoice standard |
| **XAdES-BES** | XML Advanced Electronic Signatures — Basic Electronic Signature format |
| **TLV** | Tag-Length-Value — binary encoding scheme for QR code data |
| **IRN** | Invoice Reference Number — ISTD-assigned identifier for a cleared invoice |
| **UUID** | Universally Unique Identifier (RFC 4122) — generated per invoice |
| **B2B** | Business-to-Business — Standard Tax Invoice |
| **B2C** | Business-to-Consumer — Simplified Tax Invoice |
| **Clearance** | ISTD validates and approves the invoice before it can be issued to buyer |
| **Reporting** | Invoice is reported to ISTD after issuance (B2C, async) |
| **PEM** | Privacy Enhanced Mail — base64-encoded certificate/key format |
| **OAuth2** | Authorization framework used for ISTD API authentication |
| **VAT** | Value Added Tax — 16% standard rate in Jordan (Sales Tax) |
| **QR Code** | Quick Response code embedded on printed invoice |
| **Frappe** | Python web framework underlying ERPNext |
| **ERPNext** | Open-source ERP system built on Frappe |
| **DocType** | Frappe's model/table definition |
| **Hook** | Frappe's event-driven code execution mechanism |
