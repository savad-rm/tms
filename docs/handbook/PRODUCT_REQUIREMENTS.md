# Product Requirements

## Business outcomes

The first production system must:

- Eliminate duplicate spreadsheet entry and fragmented email/document versions.
- Centralize tender, product, customer, supplier, quotation, proposal, sample, document, approval, purchase-order, shipment, invoice, and reporting information.
- Shorten proposal preparation using reusable product data, supplier pricing, templates, and automated generation.
- Maintain immutable history and version control for business-critical records and documents.
- Give each department current workflow visibility and give management operational dashboards and reports.
- Allow daily work to be completed without unofficial spreadsheets.

## In scope

- Authentication, users, roles, permissions, profiles, login history.
- Dashboard and permission-aware operational queues.
- Tender registration, team assignment, customer, items, deadlines, status, timeline, notes, documents, submission, outcome, and closure.
- Customer, product/catalogue, manufacturer/category, supplier/contact/product/certification masters.
- Supplier RFQs, invitations, quotation revisions, negotiation, comparison, and selection.
- Commercial proposal calculation, cost estimation, margin/discount control, terms, versions, PDF generation, and approval.
- Technical proposal, product compliance matrix, deviations, certificates, catalogues/datasheets, versions, PDF generation, and approval.
- Sample request, approval, preparation, dispatch, delivery/return, evaluation, and history.
- Configurable product, sample, carton, shipment, tender, barcode, and QR label/sticker generation.
- Central document metadata, ownership, permissions, versions, preview/download, archive, and history.
- Configurable multi-level approval with comments, rejection, delegation, escalation, SLA, notifications, and history.
- Tender submission record and acknowledgement.
- Award/not-awarded decision and reason.
- Purchase-order, delivery schedule, acknowledgement, partial delivery, change order, goods receipt, and history.
- Shipment planning, carrier/container/customs, milestones, inspection, proof of delivery, and history.
- Invoice generation/submission and project closure at the level required by the BRD process.
- In-app/email notifications and reminders.
- Reports, dashboards, PDF/Excel/CSV export, audit logs, lookups, templates, settings, and system health.

## Explicitly out of scope

- ERP, full accounting, payroll, HR, CRM, manufacturing, and general warehouse-management systems.
- Vehicle tracking, native mobile applications, autonomous AI decision-making, blockchain, and cryptocurrency payments.
- Microservices, Kubernetes, multi-tenant SaaS, public supplier portals, and third-party enterprise integrations in the initial release unless separately approved.

## Roles and operational ownership

| Role group | Baseline responsibilities |
|---|---|
| Sales | Receive/register tender, assign team, maintain customer/tender, commercial proposal, submission, outcome |
| Procurement | Suppliers, RFQs, quotations, comparison, supplier recommendation, supplier purchase orders |
| Technical | Tender review, technical compliance, technical proposal, certificates/catalogues, deviations |
| Finance | Cost estimation, pricing/margin review, financial approval, invoice-related review |
| Warehouse/Logistics | Samples, labels/stickers, shipment planning, delivery, inspection/proof |
| Management | Multi-level approval, monitoring, exceptions, decision support; GM and MD levels where configured |
| Administrator | Users, RBAC, lookups, templates, workflow configuration, operational settings and health |
| Executive/read-only | KPI and report visibility according to permissions |

These are role groups, not hard-coded role names. Administrators configure roles from business permissions.

## Authoritative end-to-end process

1. Receive tender from portal, email, or physical submission.
2. Register title/details, closing date, department, category, and source documents.
3. Assign Sales, Technical, Procurement, Finance, Warehouse/Logistics, and other team members.
4. Review scope, terms, conditions, requirements, and eligibility.
5. Create tender items with specifications, quantities, units, brands, and manufacturers.
6. Issue RFQs to approved suppliers/manufacturers.
7. Receive versioned quotations with price, currency, lead time, payment, and other terms.
8. Compare quotations without losing historical revisions.
9. Estimate total cost, freight, customs, tax, margin, discounts, and final price.
10. Prepare the technical proposal, compliance matrix, certificates, catalogues, datasheets, deviations, and scope.
11. Prepare the commercial proposal with offer, BOQ, price, terms, and conditions.
12. Manage requested samples through approval, preparation, dispatch, delivery/return, and evaluation.
13. Generate required sample, box, shipment, product, barcode, QR, and tender labels/stickers from templates.
14. Complete configured approvals; baseline sequence shown by the BRD is Sales -> Technical -> Finance -> GM -> MD.
15. Record submission channel, date/time, submitted package version, and acknowledgement.
16. Record client evaluation/outcome.
17. If awarded, record award and enable fulfillment.
18. Record the purchase order(s) and associated commitments.
19. Plan and execute shipment, packing, customs, inspection, delivery, and proof.
20. Generate/record invoice submission and payment-related closure evidence at the approved scope.
21. Close the project. If not awarded, record the loss reason and close directly.

## Core business rules and traceability

| Rule | Required behavior | Primary functional coverage |
|---|---|---|
| BR-001 | Unique tender number | FR-019 |
| BR-002 | Exactly one customer per tender | FR-018 plus tender/customer contract |
| BR-003 | Mandatory submission deadline and authorized audited override | Requirement gap: no dedicated FR |
| BR-004 | At least one approved tender product before RFQ | FR-025-030, FR-038 plus cross-module rule |
| BR-005 | Quotations tied to tender/RFQ and supplier; history never overwritten | FR-040-042 |
| BR-006 | Commercial and technical proposal versions; published versions immutable | FR-044 and FR-047-050 plus module rules |
| BR-007 | Mandatory approval before submission | FR-045, FR-063-070 |
| BR-008 | Immutable audit for critical actions | FR-091-094 |
| BR-009 | Documents have business owner, module, uploader, timestamp, metadata and versions | FR-051-056 |
| BR-010 | Validated lifecycle transitions with history | FR-021-022 |

## Minimum BRD reports

- Tender Status
- Supplier Report
- Quotation Comparison
- Award Ratio
- Sales Report
- Pending Samples
- Shipment Report
- Print Report

Additional approved dashboards/reports include tender counts/value/duration, supplier response/performance, proposal revisions and approval time, pending approvals/SLA, purchase orders, delayed shipments, and user activity.

## Non-functional targets

- About 10 concurrent active users initially; architecture supports growth without a rewrite.
- Dashboard/list/save target <=2 seconds; search <=3 seconds; upload initialization <=3 seconds; standard report <=10 seconds under normal load.
- Long work is asynchronous and visibly tracked.
- 99.5% availability during business hours excluding planned maintenance.
- Current major desktop browsers; desktop-first at 1366x768 and above, limited tablet operation, mobile read-only only as future consideration.
- HTTPS in production, immutable security/business audit, automated PostgreSQL backup, restoration tests, monitoring, repeatable deployment, and documented rollback.
- Dates, numbers, currencies, and formats are configurable; future localization remains possible.

