# Software Requirements Specification

**Product:** Tender Management System  
**Version:** 0.1 baseline  
**Authority:** BRD v1.0 plus explicit user decisions

## 1. Purpose and scope

TMS replaces spreadsheet, email, and fragmented document handling with one auditable web application covering tender intake through award/loss, fulfillment, invoicing evidence, and closure. It is a single-organization modular monolith, initially serving about ten concurrent internal users.

Full accounting, payroll, HR, manufacturing, general warehouse management, public supplier portals, native mobile apps, microservices, and multi-tenant SaaS are excluded from the first release.

## 2. Actors

Sales, Procurement, Technical, Finance, Warehouse/Logistics, Management (including configurable GM/MD approval levels), Administrators, and permission-scoped read-only executives. Roles are configurable permission groups, not hard-coded job titles.

## 3. Functional requirements

| ID | Requirement | Priority |
|---|---|---|
| FR-001 | Authenticate users securely, maintain session/login history, and support password reset and administrative session revocation. | Must |
| FR-002 | Administrators manage users, profiles, configurable roles, permissions, organization structure, and lookups. | Must |
| FR-003 | Enforce permission and record-scope checks in the API; hiding UI controls is not authorization. | Must |
| FR-004 | Provide permission-aware dashboards, queues, deadlines, exceptions, and notifications. | Must |
| FR-010 | Maintain versioned/audited customer records, contacts, addresses, and documents. | Must |
| FR-011 | Maintain products, categories, manufacturers, specifications, certificates, images, and approval state. | Must |
| FR-012 | Maintain suppliers, contacts, offered products, qualification/certification, and performance evidence. | Must |
| FR-020 | Register a tender with atomic human number, one customer, source, category, department, dates, owner, team, notes, and source documents. | Must |
| FR-021 | Maintain tender items with product/specification, quantity, unit, brand/manufacturer, and approval state. | Must |
| FR-022 | Enforce an explicit tender state machine and retain immutable transition history. | Must |
| FR-023 | Track submission package version, channel, timestamp, acknowledgement, client evaluation, award/loss, reason, and closure. | Must |
| FR-030 | Create RFQs from approved tender items and issue them to approved suppliers. | Must |
| FR-031 | Record versioned supplier quotation headers and line items including currency, price, lead time, and terms. | Must |
| FR-032 | Compare quotations on normalized commercial and delivery criteria without overwriting history. | Must |
| FR-040 | Build versioned commercial proposals with cost, freight, customs, tax, margin, discount, price, terms, approval, lock, and PDF output. | Must |
| FR-041 | Build versioned technical proposals with compliance matrix, deviations, scope, certificates/catalogues/datasheets, approval, lock, and PDF output. | Must |
| FR-050 | Store controlled document metadata, versions, ownership, access, preview/download/archive history, and integrity evidence. | Must |
| FR-060 | Run configurable, versioned multi-level approvals with comments, rejection, delegation, escalation, SLA, notification, and history. | Must |
| FR-070 | Track sample request, approval, preparation, dispatch, delivery/return, evaluation, and history. | Must |
| FR-071 | Generate template-controlled product, sample, carton, shipment, tender, barcode, and QR labels and retain print history. | Must |
| FR-080 | After award, manage purchase orders, schedules, acknowledgement, partial delivery, changes, receipts, and history. | Must |
| FR-081 | Plan and track shipments, packing, carrier/container/customs, milestones, inspection, exceptions, and proof of delivery. | Must |
| FR-082 | Record invoice submission and approved payment/closure evidence without becoming a general ledger. | Must |
| FR-090 | Provide in-app/email notifications, reminders, preferences, bounded retries, and delivery/read history. | Should |
| FR-091 | Provide permission-aware dashboards and BRD reports with PDF/Excel/CSV exports. | Must |
| FR-092 | Preserve immutable audit events for security, business changes, transitions, approvals, documents, and exports. | Must |
| FR-093 | Administrators manage templates, workflows, settings, health visibility, retention, and operational configuration. | Must |

## 4. Cross-cutting business rules

- Tender human numbers are unique and generated atomically; internal identifiers are UUIDs.
- A tender has exactly one customer and a required submission deadline.
- An RFQ cannot issue until at least one tender item is approved.
- Quotations and published/submitted proposals are immutable; correction creates a revision.
- Submission requires the configured approvals and a locked package version.
- Lifecycle changes occur only through named commands with guards, permission checks, reason where required, and audit.
- Archive is not delete. Critical records remain readable according to retention policy.

## 5. Non-functional requirements

| ID | Requirement/target |
|---|---|
| NFR-001 | Normal dashboard/list/save interactions p95 <= 2 s; search <= 3 s; standard report <= 10 s under agreed baseline load. |
| NFR-002 | Long-running generation, exports, email, and bulk work execute asynchronously with visible progress/failure. |
| NFR-003 | 99.5% business-hours availability excluding planned maintenance. |
| NFR-004 | HTTPS in production; secure cookies, CSRF protection, least privilege, throttling, validation, and security headers. |
| NFR-005 | PostgreSQL backups are automated; restoration is tested and documented. |
| NFR-006 | Desktop-first at 1366x768+, keyboard accessible, WCAG 2.2 AA-oriented, and usable on current major desktop browsers. |
| NFR-007 | Paginate list APIs, index measured query paths, prevent N+1 queries, and use bounded uploads/exports. |
| NFR-008 | Structured logs, metrics, health/readiness checks, job visibility, correlation IDs, and audit are available to operations. |
| NFR-009 | Repeatable container deployment, environment-separated configuration, migrations, rollback, and zero committed secrets. |
| NFR-010 | Dates, currency, numbering, time zone, templates, and business lookups are configurable where policy requires. |

## 6. Constraints and open decisions

Approved technology is Python 3.13/Django 5.2 LTS under ASGI, DRF, PostgreSQL, Redis/Celery, and React/TypeScript. Async is selective; transaction-heavy domain services remain synchronous and background jobs use Celery.

Before their dependent slices are finalized, stakeholders must resolve: customer versus supplier purchase-order semantics; invoice/payment depth; currencies, rounding and tax; numbering/time zone; sample fields; label/printer/barcode policy; supplier qualification fields; submission amendments; document storage/retention/malware policy; approval thresholds; branding/localization; and historical migration.

## 7. Acceptance baseline

A capability is complete only when authorized success, validation failure, permission denial, lifecycle guards, audit, concurrency/idempotency where relevant, API schema, automated tests, accessibility, observability, migration, and operational documentation are addressed.

