# Software Development Life Cycle (SDLC) Document
## Jordan eFatoora — ERPNext e-Invoice Integration

**Document Version:** 1.0.0
**Date:** 2024-01-01
**Project Code:** JEF-2024
**Methodology:** Agile (Scrum) with formal phase gates

---

## Table of Contents

1. [Executive Summary](#1-executive-summary)
2. [Project Overview](#2-project-overview)
3. [Phase 1: Requirements & Planning](#3-phase-1-requirements--planning)
4. [Phase 2: System Design](#4-phase-2-system-design)
5. [Phase 3: Implementation](#5-phase-3-implementation)
6. [Phase 4: Testing & Quality Assurance](#6-phase-4-testing--quality-assurance)
7. [Phase 5: Deployment & Go-Live](#7-phase-5-deployment--go-live)
8. [Phase 6: Maintenance & Support](#8-phase-6-maintenance--support)
9. [Risk Management](#9-risk-management)
10. [Change Management](#10-change-management)
11. [Project Milestones](#11-project-milestones)
12. [Team & Responsibilities](#12-team--responsibilities)
13. [Tools & Infrastructure](#13-tools--infrastructure)
14. [Metrics & KPIs](#14-metrics--kpis)

---

## 1. Executive Summary

The Jordan eFatoora project delivers a Frappe/ERPNext application that integrates ERPNext with Jordan's Income & Sales Tax Department (ISTD) electronic invoicing (eFatoora) platform. The app automates the complete e-invoice lifecycle — generation, digital signing, QR code embedding, and ISTD API submission — for B2B and B2C transactions.

**Project Duration:** 16 weeks (4 sprints of 3 weeks + 1 hardening sprint + 1 go-live sprint)
**Methodology:** Agile Scrum with regulatory compliance gates
**Success Criteria:** All Acceptance Criteria in the SRS pass; ISTD sandbox certification obtained; first production invoice submitted within SLA.

---

## 2. Project Overview

### 2.1 Business Problem

Jordanian businesses using ERPNext must comply with ISTD's mandatory e-invoicing regulation. Manual XML generation, signing, and submission is error-prone, time-consuming, and creates compliance risk. There is no existing open-source Frappe app for Jordan eFatoora.

### 2.2 Solution

A standalone, reusable Frappe app (`jordan_einvoice`) installable from GitHub onto any ERPNext instance, providing fully automated e-invoicing with ISTD.

### 2.3 Deliverables

| # | Deliverable | Format |
|---|---|---|
| D-01 | Jordan eFatoora Frappe App (source code) | GitHub repository |
| D-02 | Software Requirements Specification | `SRS.md` |
| D-03 | SDLC Document | `SDLC.md` |
| D-04 | Installation Guide | `README.md` |
| D-05 | Test Plan & Test Cases | `tests/` + `TEST_PLAN.md` |
| D-06 | User Manual | `docs/user_manual.md` |
| D-07 | ISTD Sandbox Certification Evidence | PDF report |
| D-08 | Production Deployment Runbook | `docs/deployment_runbook.md` |

### 2.4 Project Scope

**In Scope:**
- Frappe app (hooks, doctypes, utils)
- UBL 2.1 XML generation (all 4 invoice types)
- XAdES-BES digital signature
- TLV QR code (PNG + SVG)
- ISTD REST API client (clearance + reporting + cancellation)
- Retry scheduler
- Audit trail doctypes
- ERPNext UI extensions (JS)
- Print format QR integration

**Out of Scope:**
- Custom ERPNext print formats (customer's responsibility)
- ISTD portal administration
- Employee payroll e-invoicing
- Integration with non-ERPNext ERP systems
- Mobile app

---

## 3. Phase 1: Requirements & Planning

**Duration:** Weeks 1–2
**Gate:** SRS approved, project plan signed off

### 3.1 Activities

#### 3.1.1 Regulatory Research

| Task | Owner | Output |
|---|---|---|
| Review ISTD eFatoora technical specification | Business Analyst | Annotated spec document |
| Review UBL 2.1 standard sections applicable to Jordan | Tech Lead | UBL field mapping table |
| Review XAdES-BES signature requirements | Security Engineer | Signature implementation notes |
| Analyse KSA Compliance app as reference implementation | Tech Lead | Gap analysis document |
| Map Jordan-specific tax categories and VAT rates | Business Analyst | Tax mapping table |

#### 3.1.2 Stakeholder Interviews

- Interview accounts team on current invoicing pain points
- Interview IT admin on ERPNext version and server environment
- Workshop with ISTD technical contacts (sandbox access)

#### 3.1.3 Requirements Elicitation

- Document all mandatory ISTD invoice fields (see SRS Section 3.3)
- Define TLV QR code structure (see SRS Section 3.4)
- Define digital signature requirements (see SRS Section 3.5)
- Define non-functional requirements (performance, security, compatibility)

#### 3.1.4 Project Planning

- Define sprint plan (6 sprints)
- Set up GitHub repository with branch strategy
- Define Definition of Done (DoD) per sprint
- Define risk register (see Section 9)
- Obtain ISTD sandbox credentials

### 3.2 Outputs

- ✅ SRS v1.0 (approved by stakeholders)
- ✅ Sprint plan with velocity estimates
- ✅ Risk register
- ✅ GitHub repository with branch protection rules
- ✅ ISTD sandbox credentials obtained

### 3.3 Entry/Exit Criteria

| | Criteria |
|---|---|
| **Entry** | ISTD technical specification available; stakeholder access confirmed |
| **Exit** | SRS signed off by Product Owner; sandbox credentials active |

---

## 4. Phase 2: System Design

**Duration:** Weeks 3–4
**Gate:** Architecture and design reviewed and approved

### 4.1 Architecture Design

#### 4.1.1 High-Level Architecture

```
┌─────────────────────────────────────────────────────┐
│                ERPNext Instance                      │
│                                                     │
│  ┌──────────────┐    ┌────────────────────────────┐ │
│  │ Sales Invoice│───►│   jordan_einvoice app      │ │
│  │ POS Invoice  │    │                            │ │
│  └──────────────┘    │  ┌─────────────────────┐  │ │
│                      │  │ einvoice_handler.py  │  │ │
│                      │  └──────┬──────────────┘  │ │
│                      │         │                  │ │
│                      │  ┌──────▼──────────────┐  │ │
│                      │  │  xml_generator.py    │  │ │
│                      │  │  digital_signature   │  │ │
│                      │  │  qr_code.py          │  │ │
│                      │  └──────┬──────────────┘  │ │
│                      │         │                  │ │
│                      │  ┌──────▼──────────────┐  │ │
│                      │  │   api_client.py      │  │ │
│                      │  └──────┬──────────────┘  │ │
│                      └─────────┼──────────────────┘ │
│                                │                     │
│  ┌─────────────────────────────▼──────────────────┐ │
│  │  Jordan eInvoice Log  │  Jordan eInvoice Request│ │
│  └─────────────────────────────────────────────────┘ │
└─────────────────────────────────────────────────────┘
                         │ HTTPS
                         ▼
              ┌──────────────────────┐
              │   ISTD eFatoora API  │
              │  (Sandbox/Production)│
              └──────────────────────┘
```

#### 4.1.2 Data Flow Design

```
Sales Invoice Submit Event
    │
    ▼
einvoice_handler.submit_einvoice(doc)
    │
    ├─[1]─► JordanUBLInvoiceGenerator.generate()
    │           └─ Returns: xml_bytes (UBL 2.1)
    │
    ├─[2]─► digital_signature.sign_invoice_xml(xml_bytes, key, cert)
    │           └─ Returns: signed_xml_bytes (XAdES-BES)
    │
    ├─[3]─► qr_code.build_qr_tlv(...) → base64 TLV string
    │       qr_code.generate_qr_code_image(tlv) → PNG bytes
    │       qr_code.save_qr_code_to_file(...) → file_url
    │
    ├─[4]─► JordanISTDClient.submit_invoice(signed_xml_bytes, uuid)
    │           ├─ _get_access_token() → OAuth2 Bearer token
    │           └─ POST /invoices → {irn, status, ...}
    │
    └─[5]─► Update Sales Invoice fields + Jordan eInvoice Log
```

#### 4.1.3 Module Breakdown

| Module | Responsibility | Key Dependencies |
|---|---|---|
| `hooks.py` | Event wiring, scheduler registration | Frappe |
| `install.py` | Custom fields, property setters, defaults | Frappe Custom Field API |
| `xml_generator.py` | UBL 2.1 XML construction | `lxml` |
| `digital_signature.py` | XAdES-BES signing | `cryptography` |
| `qr_code.py` | TLV encoding, QR image generation | `qrcode`, `Pillow` |
| `api_client.py` | ISTD REST API HTTP client | `requests` |
| `einvoice_handler.py` | Pipeline orchestrator | All of the above |
| `scheduler.py` | Cron job handlers | `frappe` scheduler |
| `api/einvoice.py` | Whitelisted UI-callable methods | `frappe.whitelist` |

### 4.2 Database Design

#### 4.2.1 DocType ERD (Simplified)

```
Sales Invoice (ERPNext)
    │
    ├── jordan_einvoice_uuid: Data
    ├── jordan_einvoice_status: Select
    ├── jordan_irn: Data
    ├── jordan_qr_code: Attach Image
    └── jordan_invoice_type: Select
         │
         ▼
Jordan eInvoice Log (1:1)
    │ reference_doctype / reference_name → Sales Invoice
    │ uuid / irn / status / xml / qr_code_data / error
    │
    └─► Jordan eInvoice Request (1:N)
           log_reference → Jordan eInvoice Log
           endpoint / request / response / status_code
```

### 4.3 Security Design

- **Credential storage:** Frappe Password field (AES-256 at application layer, database-level encryption optional)
- **Private key handling:** Loaded into memory only in `sign_invoice_xml()`, immediately released after return
- **Transport security:** TLS 1.2+ enforced by `requests` default CA bundle; SSRF protection via fixed ISTD hostname
- **Input validation:** All XML fields escaped by `lxml` (no string concatenation in XML)
- **Access control:** DocType-level Frappe permissions (System Manager for settings, Accounts User for read-only log)

### 4.4 Error Handling Strategy

| Error Category | Handling |
|---|---|
| XML generation failure | Caught, logged, invoice flagged Failed, user notified |
| Signing failure | Caught, logged, invoice flagged Failed |
| Network timeout | `requests` raises Timeout, caught, logged, retry eligible |
| ISTD 4xx (business error) | Parsed response body logged, invoice flagged Rejected |
| ISTD 5xx (server error) | Logged, invoice flagged Failed, retry scheduled |
| Unknown exception | Python traceback stored in log, `frappe.log_error` called |

### 4.5 Design Review Checklist

- [ ] UBL 2.1 namespace declarations match ISTD specification
- [ ] All mandatory fields mapped (SRS Section 3.3)
- [ ] XAdES-BES structure reviewed against ETSI standard
- [ ] TLV tag order confirmed with ISTD spec
- [ ] OAuth2 token caching strategy reviewed
- [ ] No blocking I/O on Frappe main thread (all API calls in hook context)
- [ ] DocType permissions reviewed and principle of least privilege applied

---

## 5. Phase 3: Implementation

**Duration:** Weeks 5–12 (4 x 2-week sprints)
**Methodology:** Scrum (2-week sprints, daily standups, sprint review + retrospective)

### 5.1 Sprint 1 (Weeks 5–6): Foundation & XML Generation

**Goal:** Working UBL 2.1 XML generator with unit tests

| Story | Points | Acceptance |
|---|---|---|
| App scaffolding (hooks, install, settings DocType) | 5 | App installs cleanly; settings form opens |
| Custom fields on Sales Invoice, Customer, Company | 5 | Fields visible in ERPNext forms |
| UBL 2.1 XML generator — header and supplier party | 8 | Generated XML passes UBL schema validation |
| UBL 2.1 XML generator — customer party and payment | 5 | B2B and B2C customer sections correct |
| UBL 2.1 XML generator — tax totals and line items | 8 | Tax subtotals match ERPNext tax rows |
| Unit tests for XML generator | 5 | 100% of mandatory field assertions pass |

**Definition of Done (Sprint 1):**
- Code reviewed and merged to `develop` branch
- XML validates against UBL 2.1 XSD
- Unit tests pass in CI

### 5.2 Sprint 2 (Weeks 7–8): Digital Signature & QR Code

**Goal:** End-to-end signing and QR code working

| Story | Points | Acceptance |
|---|---|---|
| XAdES-BES signature implementation | 13 | Signed XML verifies with `xmlsec1` |
| Certificate parsing and expiry display | 3 | Expiry shown in settings on cert paste |
| TLV QR code generator | 5 | TLV decoded correctly by test script |
| QR code PNG/SVG generation | 3 | QR scannable by mobile scanner |
| QR code attached to Sales Invoice | 3 | Image appears on invoice form |
| Unit tests for signing and QR code | 5 | All assertions pass |

**Definition of Done (Sprint 2):**
- Signature verified by ISTD sandbox validator
- QR code scannable and TLV fields correct
- All tests pass

### 5.3 Sprint 3 (Weeks 9–10): ISTD API Client & Submission Pipeline

**Goal:** Full end-to-end submission to ISTD sandbox

| Story | Points | Acceptance |
|---|---|---|
| OAuth2 API client with token caching | 8 | Token obtained and refreshed correctly |
| Invoice submission endpoint | 8 | HTTP 200 from ISTD sandbox; IRN received |
| Invoice cancellation endpoint | 5 | Cancellation confirmed by ISTD |
| Status polling endpoint | 3 | Status retrieved for pending invoices |
| Jordan eInvoice Log DocType | 5 | Log created per submission with all fields |
| Jordan eInvoice Request DocType | 3 | Raw API log created per HTTP call |
| on_submit / on_cancel hooks | 5 | Hooks fire correctly on invoice events |
| Failed submission safety | 5 | Invoice saved even if ISTD call fails |
| Error notification emails | 3 | Email sent on failure if configured |

**Definition of Done (Sprint 3):**
- Full B2B and B2C invoice submitted to ISTD sandbox successfully
- IRN returned and stored
- Log records created

### 5.4 Sprint 4 (Weeks 11–12): Retry, Scheduler, UI & Polish

**Goal:** Production-ready feature set

| Story | Points | Acceptance |
|---|---|---|
| Daily retry scheduler | 5 | Failed invoices retried automatically |
| Hourly status sync scheduler | 3 | Pending invoices polled and updated |
| Manual retry from eInvoice Log | 3 | Retry button works on Log form |
| Sales Invoice JS UI (buttons, badge) | 5 | Submit eInvoice and Download XML buttons |
| POS Invoice JS UI | 3 | Submit eInvoice button on POS form |
| Credit note and debit note handling | 5 | BillingReference correct; submitted to ISTD |
| Test Connection button in settings | 3 | Health check works for both environments |
| Translation strings (_()) | 2 | All user-facing strings wrapped |
| Code cleanup and documentation | 3 | Docstrings on all public functions |

**Definition of Done (Sprint 4):**
- All SRS acceptance criteria met
- Code review passed (no critical/high issues)
- README complete and installation verified on fresh bench

---

## 6. Phase 4: Testing & Quality Assurance

**Duration:** Weeks 13–14
**Gate:** All acceptance criteria pass; ISTD sandbox certification obtained

### 6.1 Testing Levels

#### 6.1.1 Unit Testing

**Framework:** `pytest` + `frappe.tests`
**Coverage Target:** ≥ 80% statement coverage on `utils/` module

| Test Suite | Scope |
|---|---|
| `test_xml_generator.py` | All XML field mappings, mandatory fields, UBL schema |
| `test_qr_code.py` | TLV encoding correctness, QR scannability |
| `test_digital_signature.py` | Signature validity, key/cert mismatch handling |
| `test_api_client.py` | Mocked HTTP calls, token refresh, error parsing |
| `test_einvoice_handler.py` | Pipeline orchestration, failure isolation |
| `test_scheduler.py` | Retry count limits, status mapping |

**Running tests:**
```bash
bench run-tests --app jordan_einvoice
```

#### 6.1.2 Integration Testing

| Test | Method | Pass Condition |
|---|---|---|
| Full B2B invoice to ISTD sandbox | Manual / automated | HTTP 200, IRN returned |
| Full B2C invoice to ISTD sandbox | Manual / automated | HTTP 200 or async acceptance |
| Credit note to ISTD sandbox | Manual | HTTP 200, references original |
| Invoice cancellation | Manual | HTTP 200, log status=Cancelled |
| Token expiry handling | Automated | Token refreshed silently |
| Network timeout simulation | Automated mock | Log=Failed, invoice=Submitted |

#### 6.1.3 System / End-to-End Testing

| Scenario | Steps | Expected Result |
|---|---|---|
| New ERPNext site install | `bench install-app` | No errors; settings form opens |
| Complete B2B invoice flow | Create customer + invoice, submit | Status=Submitted on form |
| Retry failed invoice | Disconnect network, submit, reconnect, run scheduler | Status changes to Submitted |
| Cancel invoice | Cancel Sales Invoice in ERPNext | ISTD confirms cancellation |
| Multi-company | Two companies, two TRNs | Each uses correct TRN in XML |
| Uninstall | `bench uninstall-app` | No orphan fields or records |

#### 6.1.4 Security Testing

| Test | Tool |
|---|---|
| No credentials in logs | Log audit (grep for secret patterns) |
| TLS verification | `ssl-checker` / `curl --tlsv1.2` |
| Permission bypass attempt | Manual Frappe permission test |
| XML injection | Fuzz XML fields with special characters |
| Private key memory leak | Code review + `memory_profiler` |

#### 6.1.5 Performance Testing

| Test | Target | Tool |
|---|---|---|
| XML generation (1 item) | < 100 ms | `pytest-benchmark` |
| XML generation (500 items) | < 1,000 ms | `pytest-benchmark` |
| Signing (per invoice) | < 2,000 ms | `pytest-benchmark` |
| QR generation | < 500 ms | `pytest-benchmark` |
| End-to-end (submit to ISTD) | < 10,000 ms | Stopwatch (network dependent) |

#### 6.1.6 Regression Testing

- All unit test suites re-run after each bug fix
- ISTD sandbox submission re-verified after any XML or signature change

### 6.2 Bug Tracking

| Severity | Definition | Resolution SLA |
|---|---|---|
| Critical | App crash, data loss, compliance failure | Same day |
| High | Incorrect XML, failed submission with no retry | 1 business day |
| Medium | UI issue, incorrect error message, minor data issue | 1 week |
| Low | Cosmetic, documentation | Next sprint |

### 6.3 ISTD Sandbox Certification

Jordan ISTD requires sandbox testing before production access. The certification process involves:

1. Register on ISTD eFatoora developer portal
2. Submit test invoices (minimum set per ISTD requirements):
   - 5× Standard Tax Invoice (B2B)
   - 5× Simplified Tax Invoice (B2C)
   - 2× Credit Note
   - 2× Debit Note
   - 2× Cancellation
3. ISTD validates QR codes, signatures, and XML structure
4. ISTD issues production credentials upon certification

**Expected certification duration:** 2–4 weeks after sandbox submission

---

## 7. Phase 5: Deployment & Go-Live

**Duration:** Weeks 15–16
**Gate:** Successful production submission; monitoring active

### 7.1 Pre-Deployment Checklist

- [ ] All acceptance criteria passed
- [ ] ISTD production credentials obtained
- [ ] X.509 production certificate installed in settings
- [ ] Environment switched to "Production" in Jordan eInvoice Settings
- [ ] Test Connection verified in production environment
- [ ] Backup of ERPNext database taken
- [ ] Maintenance window communicated to users
- [ ] Monitoring/alerting configured (see 7.4)
- [ ] Rollback plan documented and reviewed

### 7.2 Deployment Steps

```bash
# On the ERPNext server (in bench directory):

# 1. Put site in maintenance mode
bench --site your-site.example.com set-maintenance-mode on

# 2. Backup
bench --site your-site.example.com backup --with-files

# 3. Get the app
bench get-app jordan_einvoice https://github.com/your-org/jordan_einvoice

# 4. Install the app
bench --site your-site.example.com install-app jordan_einvoice

# 5. Migrate
bench --site your-site.example.com migrate

# 6. Build assets
bench build --app jordan_einvoice

# 7. Restart services
bench restart

# 8. Disable maintenance mode
bench --site your-site.example.com set-maintenance-mode off

# 9. Verify
curl -s http://localhost:8000/api/method/frappe.ping | python -m json.tool
```

### 7.3 First Production Invoice

1. Create a low-value test invoice with a real customer.
2. Verify Status = Submitted.
3. Verify IRN populated.
4. Verify QR code scannable.
5. Verify Jordan eInvoice Log record created.
6. Verify ISTD portal shows the invoice.

### 7.4 Monitoring

| Monitor | Method | Alert Threshold |
|---|---|---|
| Failed submissions | Jordan eInvoice Log (status=Failed count) | > 5 per hour |
| ISTD API error rate | Jordan eInvoice Request (4xx/5xx rate) | > 10% |
| Certificate expiry | Settings (certificate_expiry field) | < 30 days |
| Scheduler health | Frappe scheduler status | Stopped > 5 min |
| ERPNext error log | `frappe.log_error` with title "Jordan eFatoora" | Any Critical error |

### 7.5 Rollback Plan

If critical issues occur post-deployment:

```bash
# Option 1: Uninstall the app (preserves ERPNext data)
bench --site your-site.example.com uninstall-app jordan_einvoice
bench --site your-site.example.com migrate
bench restart

# Option 2: Restore from backup (if DB migration caused issues)
bench --site your-site.example.com restore /path/to/backup.sql.gz
bench restart
```

> Invoices submitted to ISTD during the rollback window must be manually cancelled on the ISTD portal.

### 7.6 User Training

| Audience | Training Topic | Duration |
|---|---|---|
| Accounts Users | Using eFatoora status fields, reading QR codes | 1 hour |
| Accounts Managers | Reviewing eInvoice logs, manual retry, cancellation | 2 hours |
| IT Admins | Settings configuration, certificate management, scheduler | 3 hours |
| Help Desk | Common error messages and resolution steps | 1 hour |

---

## 8. Phase 6: Maintenance & Support

### 8.1 Support Tiers

| Tier | Scope | Response SLA |
|---|---|---|
| L1 (Help Desk) | Basic config questions, known issue resolution | 4 business hours |
| L2 (Developer) | Bug fixes, API response changes, certificate renewal | 1 business day |
| L3 (ISTD Liaison) | ISTD policy changes, API specification updates | 1 week |

### 8.2 Routine Maintenance Tasks

| Frequency | Task |
|---|---|
| Monthly | Review eInvoice Logs for trends; check error rates |
| Quarterly | Review ISTD specification for updates |
| 60 days before cert expiry | Renew X.509 certificate with ISTD |
| Per ERPNext release | Test compatibility on staging; update if needed |
| Per ISTD API version | Update `api_client.py` endpoints and payload mapping |

### 8.3 Certificate Renewal Process

1. Generate a new private key and CSR.
2. Submit CSR to ISTD CA via eFatoora portal.
3. Receive new X.509 certificate.
4. In Jordan eInvoice Settings: paste new Certificate (PEM) and Private Key (PEM).
5. Save settings — expiry date updates automatically.
6. Click Test Connection to verify.

### 8.4 Versioning & Release Process

- **Semantic versioning:** `MAJOR.MINOR.PATCH`
- **MAJOR:** Breaking changes, ISTD spec major version
- **MINOR:** New features, new invoice types
- **PATCH:** Bug fixes, security patches

**Release process:**
1. Create `release/vX.Y.Z` branch from `develop`
2. Update `__version__` in `__init__.py`
3. Update `CHANGELOG.md`
4. Run full test suite + ISTD sandbox validation
5. Merge to `main` and tag
6. Publish GitHub release

### 8.5 Dependency Management

| Dependency | Current Version | Monitor |
|---|---|---|
| `lxml` | ≥ 4.9.0 | Security advisories |
| `cryptography` | ≥ 41.0.0 | Security advisories |
| `qrcode[pil]` | ≥ 7.4.0 | PyPI releases |
| `requests` | ≥ 2.31.0 | Security advisories |
| Frappe Framework | v14 / v15 | Release notes |
| ERPNext | v14 / v15 | Release notes |

---

## 9. Risk Management

### 9.1 Risk Register

| ID | Risk | Probability | Impact | Severity | Mitigation | Owner |
|---|---|---|---|---|---|---|
| R-01 | ISTD API changes without notice | Medium | High | High | Monitor ISTD developer newsletter; version-lock endpoint URLs | Tech Lead |
| R-02 | Certificate expiry causes all submissions to fail | Medium | Critical | Critical | 60-day expiry alert; certificate renewal SOP | IT Admin |
| R-03 | ISTD API downtime | Low | High | Medium | Retry scheduler; no invoice blocking | Tech Lead |
| R-04 | Frappe/ERPNext version incompatibility | Low | Medium | Medium | Test on each major release; maintain v14+v15 test matrix | QA |
| R-05 | Private key compromise | Low | Critical | High | HSM recommendation; access control; audit log | Security |
| R-06 | Regulatory change (new fields, format) | Medium | High | High | Modular XML generator; quarterly spec review | BA |
| R-07 | Performance degradation with high invoice volume | Low | Medium | Medium | Async submission option; performance benchmarks | Dev |
| R-08 | Duplicate invoice submission (UUID collision) | Very Low | High | Medium | UUID v4 generation; unique constraint on UUID in log | Dev |
| R-09 | Data loss from uninstall without backup | Low | High | Medium | Uninstall warning in README; backup reminder in runbook | IT Admin |
| R-10 | Incorrect TRN causes ISTD rejection | Medium | Medium | Medium | TRN format validation in settings; sandbox testing | BA |

### 9.2 Risk Response Strategies

**R-01 (API Changes):** Maintain `api_client.py` as a single abstraction layer. Subscribe to ISTD developer mailing list. Designate a developer as ISTD Liaison.

**R-02 (Cert Expiry):** Implement in-app alert when certificate expires within 30 days (dashboard notification + email). Document renewal SOP. Test renewal procedure in sandbox.

**R-03 (API Downtime):** Invoice submission failures are non-blocking. Scheduler retries within 24 hours. Email alert on > 5 failures/hour.

**R-05 (Key Compromise):** Recommend hardware security module (HSM) for production certificates. Restrict server access to the private key file. Rotate key immediately on suspicion.

**R-06 (Regulatory Change):** Quarterly review of ISTD eFatoora specification. XML generator designed for field addition without breaking existing logic.

---

## 10. Change Management

### 10.1 Change Control Process

1. **Change Request** — Submit via GitHub Issue with label `change-request`
2. **Impact Assessment** — Tech Lead evaluates effort, risk, and ISTD compliance impact
3. **Approval** — Product Owner approves; regulatory changes fast-tracked
4. **Implementation** — In next sprint or emergency hotfix
5. **Testing** — Unit + integration + ISTD sandbox (for XML/API changes)
6. **Deployment** — Standard or emergency release process
7. **Documentation** — CHANGELOG.md, SRS updated if requirements change

### 10.2 Emergency Hotfix Process

For Critical/High severity issues (e.g., ISTD API breaking change):

1. Create `hotfix/description` branch from `main`
2. Fix, test (abbreviated), ISTD sandbox validate
3. Merge to `main` and `develop`
4. Tag and release immediately
5. Notify all customers

---

## 11. Project Milestones

| Milestone | Target Week | Criteria |
|---|---|---|
| M-01: Project Kickoff | Week 1 | Team assembled; ISTD sandbox access |
| M-02: SRS Approved | Week 2 | SRS signed off by stakeholders |
| M-03: Architecture Approved | Week 4 | Design reviewed; no open blocking issues |
| M-04: XML Generator Complete | Week 6 | UBL 2.1 schema validation passes |
| M-05: Signing & QR Complete | Week 8 | Sandbox validator accepts signed invoice |
| M-06: ISTD API Integration Complete | Week 10 | Full B2B + B2C submission to sandbox |
| M-07: Feature Complete | Week 12 | All sprint stories delivered; DoD met |
| M-08: QA Sign-Off | Week 14 | All AC pass; no open Critical/High bugs |
| M-09: ISTD Certification | Week 15 | Production credentials received |
| M-10: Go-Live | Week 16 | First production invoice submitted |

---

## 12. Team & Responsibilities

| Role | Responsibilities |
|---|---|
| **Product Owner** | Requirement prioritization, stakeholder liaison, acceptance sign-off |
| **Tech Lead** | Architecture, code review, technical ISTD liaison, release management |
| **Backend Developer (x2)** | Python modules (XML, signing, API client, handler, scheduler) |
| **Frontend Developer** | Frappe JS extensions (sales_invoice.js, pos_invoice.js) |
| **Business Analyst** | ISTD spec interpretation, field mapping, UAT coordination |
| **QA Engineer** | Test plan, test execution, defect management, ISTD sandbox validation |
| **IT Admin** | Server setup, deployment, certificate management |
| **Security Engineer** | Security design review, key management guidance |

---

## 13. Tools & Infrastructure

### 13.1 Development Tools

| Tool | Purpose |
|---|---|
| GitHub | Source control, issues, releases |
| GitHub Actions | CI/CD (lint, typecheck, unit tests) |
| VS Code / PyCharm | IDE |
| `pytest` | Unit testing |
| `xmllint` / `xmlsec1` | XML schema and signature validation |
| `black` + `flake8` | Python code formatting and linting |
| ESLint (Frappe preset) | JavaScript linting |

### 13.2 CI Pipeline (GitHub Actions)

```yaml
# .github/workflows/ci.yml
on: [push, pull_request]
jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v3
      - name: Set up Python
        uses: actions/setup-python@v4
        with:
          python-version: '3.10'
      - name: Install dependencies
        run: pip install -r requirements.txt
      - name: Lint
        run: flake8 jordan_einvoice/
      - name: Unit Tests
        run: pytest tests/ -v --tb=short
```

### 13.3 Environments

| Environment | Purpose | ISTD Connection |
|---|---|---|
| Local (bench) | Individual developer development | Sandbox |
| Staging | Integration testing, QA | Sandbox |
| UAT | User acceptance testing | Sandbox |
| Production | Live invoicing | Production |

---

## 14. Metrics & KPIs

### 14.1 Development Metrics

| Metric | Target |
|---|---|
| Sprint velocity | Stable within ±15% across sprints |
| Test coverage (utils/) | ≥ 80% |
| Open Critical bugs at release | 0 |
| Open High bugs at release | 0 |
| Code review coverage | 100% of PRs |

### 14.2 Operational KPIs (Post Go-Live)

| KPI | Target | Measurement |
|---|---|---|
| eInvoice submission success rate | ≥ 99% | Jordan eInvoice Log |
| ISTD API average response time | < 5 seconds | Jordan eInvoice Request duration_ms |
| Failed submissions retried within 24h | 100% | Scheduler run logs |
| Certificate expiry alerts sent on time | 100% | Monitoring alerts |
| Compliance rate (invoices submitted to ISTD) | 100% | Log vs ERPNext invoice count |
| Mean time to resolve submission failures | < 4 hours | Issue tracker |

### 14.3 Compliance Metrics

| Metric | Target |
|---|---|
| Standard Tax Invoices cleared before delivery | 100% |
| Simplified Tax Invoices reported within 24h | 100% |
| Credit/Debit Notes submitted within 24h | 100% |
| ISTD rejected invoices resubmitted within SLA | 100% |
| Invoices retained for 5+ years | 100% |
