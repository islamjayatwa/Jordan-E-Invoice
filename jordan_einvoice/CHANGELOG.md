# Changelog

All notable changes to the Jordan eFatoora app are documented here.
Format follows [Keep a Changelog](https://keepachangelog.com/en/1.0.0/).

## [1.0.0] — 2024-01-01

### Added
- Initial release of Jordan eFatoora ERPNext integration
- UBL 2.1 XML invoice generation for all 4 invoice types
- XAdES-BES digital signature using ISTD-issued X.509 certificate
- TLV QR code generation (PNG + SVG)
- ISTD REST API client with OAuth2 client credentials auth
- Auto-submission on Sales Invoice and POS Invoice submit
- Invoice cancellation support
- Daily retry scheduler for failed submissions
- Hourly status sync for pending invoices
- Jordan eInvoice Log and Jordan eInvoice Request audit trail doctypes
- Custom fields on Sales Invoice, POS Invoice, Customer, Company
- Jordan eInvoice Settings singleton with sandbox/production switching
- Sales Invoice and POS Invoice JS form extensions
- Test Connection button in settings
- Full README, SRS, and SDLC documentation
