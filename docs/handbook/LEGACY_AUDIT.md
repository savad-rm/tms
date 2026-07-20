# Conflict and Requirements Gap Register

This register prevents generated contradictions or missing details from becoming accidental implementation decisions.

## Resolved document conflicts

| Topic | Authoritative decision | Rejected drift |
|---|---|---|
| Product | Greenfield Tender Management System for medical/pharma trading | STAX PLUS interpretation |
| Organization model | Single organization initially | Multi-tenant SaaS and mandatory `tenant_id` |
| Backend | Python 3.13, Django 5, Django REST Framework | FastAPI; Java/Spring generic standards |
| Frontend | React + TypeScript + Vite | Angular |
| UI system | Tailwind + Shadcn + Lucide; RHF/Zod/TanStack Table | Bootstrap or unrelated UI systems |
| Architecture | Modular monolith, one deployable backend, one PostgreSQL database | Microservices |
| Authentication | Django session authentication + CSRF for browser | JWT-only rule |
| Initial deployment | Local Ubuntu, Docker Compose, Nginx, Gunicorn | Kubernetes/Helm/cloud-first platform |
| Scale | About 10 concurrent users; optimize DB/query/cache/async first | Enterprise distributed scaling by default |
| Operations | Practical dev/QA/UAT/production separation as resources allow | Mandatory seven-cluster environment topology |

## BRD-over-module lifecycle corrections

The BRD process diagram includes Client Evaluation, Not Awarded with reason, Invoice, and Project Closed. The later Tender module lifecycle omitted them. The optimized domain lifecycle restores them. `Cancelled` is also recognized by the business KPIs/requirements, but its permitted source states require approval.

## Blocking requirements gaps

These require user/business decisions before their affected modules are implemented:

### Purchase-order meaning

The BRD says “receive Purchase Order from client,” while the generated module says the purchase order references one supplier and is issued to that supplier. Decide whether TMS needs:

- Customer award/PO receipt only.
- Supplier procurement PO only.
- Both, with separate entities and traceability between them.

### Invoice and payment closure

The BRD requires invoice generation/submission and says project closure follows payment received, but the functional requirements, schema, module specifications, and out-of-scope full accounting statement do not define invoice/payment depth. Define fields, approval, tax, numbering, document output, payment evidence, and whether accounting integration is future-only.

### Samples

FR-057 through FR-062 define the lifecycle, but there is no complete Sample module specification or schema. Confirm inventory/reservation, ownership, return rules, evaluation, damage/loss, quantities, deadlines, and whether samples are customer-facing or tender-line-specific.

### Labels and stickers

BRD scope requires sample/box/shipping/product/tender/barcode/QR labels, but no formal FR range, schema, module spec, template variables, dimensions, printer languages, barcode standard, QR payload, reprint control, or approval rules exist.

### Supplier core specification

The master jumps directly to “Supplier Module User Interface Specification.” It lacks the supplier lifecycle/business-rule section present for other modules. Confirm qualification states, duplicate criteria, preferred status, manufacturer relationships, performance calculation, suspension/archive rules, and certification-expiry behavior.

### Pricing and finance

Confirm base/reporting currencies, exchange-rate source/date/locking, freight/customs/tax formulas, rounding precision, margin definition, discount thresholds, manual-override authority, profitability visibility, and Qatar-specific tax/regulatory needs.

### Tender numbering and time

Confirm number format/sequence/reset, official time zone, deadline override authority, reminder schedule, and portal/email/physical source fields.

### Submission and amendments

Define channels, acknowledgement evidence, late submission, re-submission/amendment rules, package manifest, electronic-signature needs, and external portal integration (initially manual record unless approved).

### Document operations

Confirm launch storage backend/capacity, max size/types, malware scanning, preview formats, retention/disposal, backup RPO/RTO, version numbering, and whether check-in/check-out/OCR are launch requirements or generated overreach.

### Approval configuration

BRD depicts Sales -> Technical -> Finance -> GM -> MD. Define when levels are required, parallel/sequential behavior, thresholds, delegation, self-approval exceptions, SLA/escalation, amendment reapproval, and digital-signature requirements.

### Branding and localization

No exact color palette/logo or approved Arabic requirement exists. Confirm brand tokens, language(s), Qatar date/currency/number expectations, and whether RTL is launch scope.

### Historical migration

Business assumptions say historical tender data may require migration, but source spreadsheets, quality rules, mapping, deduplication, attachment migration, cutover, and reconciliation are undefined.

## Non-blocking but required pre-launch decisions

- Exact dependency versions and support policy.
- Client server-state/cache approach.
- PDF/Excel/label generation libraries.
- Email provider and deliverability/retry rules.
- Monitoring/logging stack and retention.
- Backup RPO/RTO and off-host destination.
- CI provider and branch/release strategy.
- Performance dataset sizes beyond ten concurrent users.

## Known legacy defects

- The legacy traceability table maps BR identifiers to incorrect FR numbers.
- Supplier specification is structurally incomplete.
- Data dictionary lacks multiple required BRD capabilities and some line/version tables.
- Formal use cases stop at tender submission and do not cover samples, labels, outcome, fulfillment, invoice, or closure.
- Roadmap Phase 1 omits samples/labels even though the BRD places them in scope.
- All generated handbook sections are marked Draft; the user or business owner must approve resolved decisions.

When a gap is resolved, replace it with a dated decision and update affected requirements, feature blueprint, data/API contracts, and tests. Do not silently delete history.

