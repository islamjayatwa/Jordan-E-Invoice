# Jordan eFatoora — ERPNext e-Invoice Integration

[![Frappe Version](https://img.shields.io/badge/Frappe-v14%20%7C%20v15-blue)](https://frappe.io)
[![ERPNext Version](https://img.shields.io/badge/ERPNext-v14%20%7C%20v15-blue)](https://erpnext.com)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](./license.txt)

A Frappe/ERPNext app that integrates ERPNext with the Jordan Income & Sales Tax Department (ISTD) **eFatoora** electronic invoicing system. Modeled after the KSA Compliance app, it automates UBL 2.1 XML invoice generation, XAdES-BES digital signing, QR code embedding, and ISTD API submission — directly from ERPNext Sales Invoices and POS Invoices.

---

## Table of Contents

1. [Features](#features)
2. [Requirements](#requirements)
3. [Installation](#installation)
4. [Configuration](#configuration)
5. [Usage](#usage)
6. [Updating](#updating)
7. [Uninstalling](#uninstalling)
8. [Architecture](#architecture)
9. [Troubleshooting](#troubleshooting)
10. [Contributing](#contributing)
11. [License](#license)

---

## Features

| Feature | Description |
|---|---|
| **UBL 2.1 XML Generation** | Fully compliant Jordan ISTD eFatoora XML invoices |
| **Digital Signing (XAdES-BES)** | Signs invoices with your ISTD-issued X.509 certificate |
| **QR Code (TLV)** | Generates QR codes with TLV-encoded invoice data per ISTD spec |
| **B2B & B2C Support** | Standard Tax Invoice (clearance) and Simplified Tax Invoice (reporting) |
| **Credit & Debit Notes** | Handles return invoices and adjustments |
| **Auto Submission** | Submits to ISTD automatically on Sales Invoice submit |
| **Retry Mechanism** | Scheduled daily retry of failed submissions |
| **Status Sync** | Hourly polling of ISTD for Pending invoice status |
| **Audit Trail** | Full API request/response log per invoice |
| **Multi-Company** | Configurable per ERPNext company |
| **Sandbox Support** | Test against ISTD sandbox before going live |

---

## Requirements

| Dependency | Minimum Version |
|---|---|
| Python | 3.10+ |
| Frappe Framework | v14.x or v15.x |
| ERPNext | v14.x or v15.x |
| Node.js | 18+ |
| MariaDB / PostgreSQL | 10.6+ / 12+ |

> **Note:** This app requires an active ISTD eFatoora developer account and API credentials. Register at [https://efatura.istd.gov.jo](https://efatura.istd.gov.jo).

---

## Installation

### Option 1 — Install via bench (recommended)

```bash
# 1. Activate your bench environment
cd /path/to/your/bench

# 2. Get the app from GitHub
bench get-app jordan_einvoice https://github.com/your-org/jordan_einvoice

# 3. Install on your site
bench --site your-site.example.com install-app jordan_einvoice

# 4. Run database migrations
bench --site your-site.example.com migrate

# 5. Build assets
bench build --app jordan_einvoice

# 6. Restart bench
bench restart
```

### Option 2 — Install on a fresh Frappe + ERPNext site

```bash
# 1. Create a new bench
bench init my-bench --frappe-branch version-15
cd my-bench

# 2. Get ERPNext
bench get-app erpnext https://github.com/frappe/erpnext --branch version-15

# 3. Get jordan_einvoice
bench get-app jordan_einvoice https://github.com/your-org/jordan_einvoice

# 4. Create a new site
bench new-site your-site.example.com \
  --mariadb-root-password <root_password> \
  --admin-password <admin_password>

# 5. Install ERPNext on site
bench --site your-site.example.com install-app erpnext

# 6. Install jordan_einvoice on site
bench --site your-site.example.com install-app jordan_einvoice

# 7. Migrate and build
bench --site your-site.example.com migrate
bench build
bench restart
```

### Option 3 — Docker (Frappe Docker)

```yaml
# In your apps.json / apps.txt for frappe_docker, add:
[
  {
    "url": "https://github.com/your-org/jordan_einvoice",
    "branch": "main"
  }
]
```

Follow the [Frappe Docker documentation](https://github.com/frappe/frappe_docker) for full setup.

---

## Configuration

After installation, open ERPNext and go to:

**Search → Jordan eInvoice Settings**

### Step 1: Environment

| Field | Description |
|---|---|
| **Environment** | `Sandbox` (testing) or `Production` |
| **Production API Endpoint** | `https://efatura.istd.gov.jo/api/v1` (default) |
| **Sandbox API Endpoint** | `https://sandbox.efatura.istd.gov.jo/api/v1` (default) |
| **Client ID** | From your ISTD developer portal |
| **Client Secret** | From your ISTD developer portal |
| **Taxpayer VAT/TRN Number** | Your 15-digit Tax Registration Number |

### Step 2: Digital Certificate

1. Obtain your X.509 signing certificate from the ISTD portal.
2. Export it in PEM format.
3. Paste the **Certificate (PEM)** and **Private Key (PEM)** into the respective fields.
4. Enter the certificate password if the private key is encrypted.

### Step 3: Company Information

| Field | Description |
|---|---|
| **Company** | Your ERPNext company |
| **Company Name (Arabic)** | Required for XML generation |
| **Company Address** | ERPNext address linked to your company |

### Step 4: Customer Setup

For **B2B invoices**, each customer must have:
- **Tax Registration Number (TRN)** — Enter in the Customer master under "Jordan Tax Number"

### Step 5: Test Connection

Click **Test Connection** in the settings form to verify ISTD API reachability.

---

## Usage

### Automatic Submission

With **Auto Submit eInvoice on Sales Invoice Submit** enabled:

1. Create and submit a **Sales Invoice** as normal in ERPNext.
2. The app intercepts the submission, generates the UBL XML, signs it, and submits to ISTD.
3. The invoice is updated with:
   - **eInvoice UUID** — ISTD's unique identifier
   - **eInvoice Status** — `Submitted` / `Rejected` / `Failed`
   - **IRN** — Invoice Reference Number from ISTD
   - **QR Code** — Embedded in the invoice

### Manual Submission

If auto-submit is disabled or a submission failed:

1. Open the submitted Sales Invoice.
2. Go to **Jordan eFatoora → Submit eInvoice**.

### POS Invoices (Simplified)

POS Invoices are treated as **Simplified Tax Invoices** (B2C). Enable **Submit Simplified Invoices** in settings.

### Credit & Debit Notes

Return invoices created against submitted invoices are automatically classified as **Credit Notes** and submitted to ISTD with the original invoice reference.

### Viewing eInvoice Logs

Go to **Jordan eInvoice Log** (search) to see the full audit trail:
- XML content (raw and signed)
- QR code data
- ISTD API responses
- Retry history

### Downloading the XML

From an eInvoice Log record, use **Actions → Download XML** or use the button on the Sales Invoice form.

---

## Updating

```bash
cd /path/to/bench

# Pull latest changes
bench get-app jordan_einvoice https://github.com/your-org/jordan_einvoice

# Migrate
bench --site your-site.example.com migrate

# Rebuild assets
bench build --app jordan_einvoice

# Restart
bench restart
```

---

## Uninstalling

```bash
bench --site your-site.example.com uninstall-app jordan_einvoice
bench --site your-site.example.com migrate
bench restart
```

> **Warning:** Uninstalling removes all custom fields from Sales Invoice, POS Invoice, Customer, and Company. Export your eInvoice logs before uninstalling.

---

## Architecture

```
jordan_einvoice/
├── jordan_einvoice/          # Python package
│   ├── hooks.py              # Frappe hooks (doc_events, scheduled tasks)
│   ├── install.py            # after_install / before_uninstall
│   ├── jordan_einvoice_module/
│   │   └── doctype/
│   │       ├── jordan_einvoice_settings/   # Singleton settings
│   │       ├── jordan_einvoice_log/        # Per-invoice submission log
│   │       └── jordan_einvoice_request/    # Raw HTTP request log
│   ├── utils/
│   │   ├── xml_generator.py     # UBL 2.1 XML builder (lxml)
│   │   ├── digital_signature.py # XAdES-BES signing (cryptography)
│   │   ├── qr_code.py           # TLV QR code generator (qrcode)
│   │   ├── einvoice_handler.py  # Pipeline orchestrator
│   │   ├── api_client.py        # ISTD REST API client
│   │   └── scheduler.py         # Cron job handlers
│   ├── api/
│   │   └── einvoice.py          # Whitelisted endpoints for UI
│   └── public/
│       ├── js/                  # Client-side Frappe form extensions
│       └── css/                 # UI styles
├── setup.py
├── requirements.txt
└── README.md
```

### Invoice Submission Flow

```
Sales Invoice Submit
       │
       ▼
einvoice_handler.submit_einvoice()
       │
       ├─► xml_generator.generate()        → UBL 2.1 XML (lxml)
       │
       ├─► digital_signature.sign()        → XAdES-BES signed XML
       │
       ├─► qr_code.build_qr_tlv()          → TLV base64 + PNG
       │
       ├─► api_client.submit_invoice()     → POST to ISTD API
       │
       └─► Update Sales Invoice fields + Jordan eInvoice Log
```

---

## Troubleshooting

### Connection Test Fails

- Verify **Client ID** and **Client Secret** are correct.
- Check that the ISTD sandbox/production URL is reachable from your server.
- Check firewall rules — outbound HTTPS (port 443) must be open to ISTD endpoints.

### Certificate Errors

- Ensure the certificate is in **PEM format** (begins with `-----BEGIN CERTIFICATE-----`).
- Verify the private key matches the certificate.
- If the key is encrypted, set the **Certificate Password** field.

### Submission Fails with `401 Unauthorized`

- Your OAuth credentials may be incorrect or expired.
- Regenerate the client secret from the ISTD portal and update settings.

### Invoice Rejected by ISTD

- Check the **Response Message** in the Jordan eInvoice Log.
- Common rejections: missing customer TRN, incorrect VAT number, duplicate UUID.
- Fix the underlying data issue, then use **Retry** from the eInvoice Log.

### Scheduled Retry Not Running

- Ensure the bench scheduler is running: `bench scheduler status`
- Start if stopped: `bench start` or configure Supervisor/systemd.

---

## Contributing

1. Fork the repository.
2. Create a feature branch: `git checkout -b feature/your-feature`
3. Follow Frappe coding standards (PEP 8, Frappe ESLint rules).
4. Test against the ISTD sandbox.
5. Submit a Pull Request.

---

## License

[MIT License](./license.txt) — © 2024 Your Company
