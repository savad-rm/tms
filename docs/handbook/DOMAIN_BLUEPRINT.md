# Domain, Data, and API Blueprint

## Module map

| Module | Owns | Depends on |
|---|---|---|
| Identity & RBAC | users, roles, permissions, sessions/login history | shared audit |
| Administration | organization structure, lookups, settings, templates, workflow configuration | identity |
| Customer | customers, contacts, addresses, documents, activity | identity, documents |
| Product | products, categories, manufacturers, specifications, certificates/images | documents |
| Supplier | suppliers, contacts, products, qualifications, certifications, performance | product, documents |
| Tender | tender root, team, items, deadline, lifecycle, notes, timeline, submission/outcome | customer, product, identity, documents |
| RFQ | RFQs, invited suppliers, items, quotation revisions, negotiation, comparison, selection | tender, supplier, product |
| Commercial Proposal | pricing source, costs, freight/customs/tax, margin, discounts, terms, versions | tender, RFQ, approvals, documents |
| Technical Proposal | compliance matrix, scope, deviations, certificates/catalogues, versions | tender, product, commercial proposal, approvals, documents |
| Samples & Labels | sample lifecycle/evaluation and template-driven printable labels | tender, product, customer, documents |
| Approvals | versioned definitions, workflow instances, steps, decisions, delegation/escalation/SLA | identity and approved business entities |
| Documents | metadata, storage key, category, versions, permissions, archive/download history | identity and owning entities |
| Purchase Orders | post-award order header/lines, acknowledgement, schedule, changes, receipts | tender, supplier, product, approvals |
| Shipments | shipment/lines, carrier/container/customs, milestones, inspection/POD | purchase orders, documents |
| Invoice & Closure | invoice/submission/payment evidence and final closure | awarded tender, purchase orders, shipments, documents |
| Notifications | templates, preferences, queue/delivery/read/retry history | business events, identity |
| Reporting | permission-aware read models, exports, schedules, KPI snapshots | all modules, never writes business data |
| Audit | immutable action/transition/security records | identity and all modules |

## Baseline data model

The legacy data dictionary already identifies these tables or concepts:

```text
users, roles, permissions, user_roles, role_permissions
customers, customer_contacts
products, product_categories, manufacturers, product_documents
suppliers, supplier_contacts, supplier_products
tenders, tender_products, tender_documents, tender_status_history
rfqs, rfq_items, supplier_quotations
commercial_proposals, commercial_proposal_items
technical_proposals, compliance_matrix_items
documents
approvals, approval_steps
purchase_orders, purchase_order_lines
shipments, shipment_items, shipment_milestones
notifications, audit_logs, system_configuration
```

Before implementation, complete the missing schema for:

- Tender team assignments, submissions, outcome/loss reason.
- Quotation line items and revision history (a header-only quotation cannot support comparison).
- Proposal version records and generated artifacts.
- Customer/supplier addresses and supplier certifications/performance evidence.
- Sample requests, movements/status history, evaluations, and inventory reference if truly required.
- Label/sticker templates, print jobs, generated outputs, barcode/QR payload policy.
- Approval definitions/versions, delegations, escalations, comments, and SLA events.
- Purchase-order schedules, acknowledgements, receipts, and change orders.
- Shipment carriers, containers, customs documents, inspections, POD, and exceptions.
- Invoices and project-closure evidence if confirmed at detailed scope.
- Notification templates/preferences/delivery attempts.
- Document versions and entity relationships rather than a single polymorphic owner field where integrity would be weak.

No migration should be written for a missing concept until its fields, invariants, ownership, retention, and acceptance criteria are approved.

## Identifier and history policy

- Internal ID: UUID.
- Human identifier: module-specific unique number/code generated atomically and independently from the UUID.
- Historical/approved/submitted records are immutable; amendments create a new version or controlled change record.
- Status history stores from-state, to-state, actor, timestamp, reason/comment, correlation ID, and override authority when used.
- Archive is not delete. An archived root becomes read-only except for explicitly permitted restore or retention operations.

## Tender lifecycle

The BRD owns the overall process. Use a state machine with explicit allowed transitions and guards.

```text
Draft -> Open -> RFQ Preparation -> RFQ Issued -> Quotation Collection
-> Commercial Proposal -> Technical Proposal -> Internal Approval
-> Ready for Submission -> Submitted -> Client Evaluation

Client Evaluation -> Awarded -> Purchase Order -> Shipment -> Invoice/Closure -> Closed -> Archived
Client Evaluation -> Not Awarded -> Closed -> Archived

Any active state -> Cancelled only with permission, reason, and audit
```

The legacy tender module omitted Client Evaluation, Not Awarded, Invoice, and Cancelled despite the BRD/process/KPIs. The resolved lifecycle above preserves the higher-priority source; exact transition permissions require approval before implementation.

## Dependent lifecycles

- Customer: Draft -> Pending Verification -> Active -> Inactive -> Archived.
- Product: Draft -> Pending Review -> Approved -> Active -> Inactive -> Archived.
- RFQ: Draft -> Supplier Selection -> Pending Approval -> Approved -> Issued -> Supplier Response -> Evaluation -> Negotiation -> Supplier Selected -> Closed -> Archived.
- Commercial proposal: Draft -> Pricing -> Internal Review -> Pending Approval -> Approved -> Locked -> Submitted -> Archived.
- Technical proposal: Draft -> Engineering Preparation -> Technical Review -> Pending Approval -> Approved -> Locked -> Submitted -> Archived.
- Approval instance: Pending -> In Progress -> Approved or Rejected -> Completed -> Archived. Definitions have their own Draft/Published/Retired versions.
- Purchase order: Draft -> Pending Approval -> Approved -> Issued -> Supplier Acknowledged -> Partially Delivered -> Fully Delivered -> Completed -> Closed -> Archived.
- Shipment: Draft -> Planned -> Approved -> Ready for Dispatch -> Dispatched -> In Transit -> Customs Clearance -> Delivered -> Inspected -> Accepted -> Completed -> Archived.
- Sample: Requested -> Approved -> Prepared -> Dispatched -> Delivered -> Returned or Completed; Cancelled is terminal. Evaluation requirements remain to be detailed.
- Document: Draft/Uploaded -> Reviewed -> Approved/Active -> Archived -> retention disposition, subject to policy.
- Notification: Created -> Queued -> Processing -> Delivered -> Read/Archived; failures enter bounded retry then terminal failed state.

## API resource families

The initial API surface uses `/api/v1/` and includes:

- `auth`, `users`, `roles`, `permissions`, `profile`
- `customers`, `products`, `manufacturers`, `categories`, `suppliers`
- `tenders` with nested team, items, documents, timeline, submissions, outcome and history
- `rfqs` with items, invitations, quotation revisions, comparison, negotiation and selection
- `commercial-proposals`, `technical-proposals`, versions, generation and approval submission
- `samples`, `label-templates`, `print-jobs`
- `workflows`, `approvals`, inbox, decisions, delegation and history
- `documents`, versions, preview/download, check-in/out only if required, archive and history
- `purchase-orders`, schedules, acknowledgements, receipts, change orders and history
- `shipments`, milestones, customs, inspections, proof of delivery and history
- `invoices` and `closures` only after detailed gap resolution
- `notifications`, templates, preferences and delivery history
- `reports`, dashboards, KPIs, executions, schedules and exports
- `audit-logs`, lookups, system settings and health for authorized administrators

Lifecycle changes use named commands such as `/submit`, `/approve`, `/reject`, `/issue`, `/dispatch`, `/record-outcome`, and `/archive`; each invokes the domain service and guard checks rather than setting status directly.

## Cross-module event catalogue

At minimum define internal events for:

- Tender created, owner/team changed, deadline approaching, ready for approval, submitted, awarded, not awarded, closed.
- RFQ issued, quotation received/revised, evaluation ready, supplier selected.
- Proposal version generated, approval requested, approved, rejected, locked.
- Sample approved/dispatched/delivered/overdue/returned.
- Purchase order issued/acknowledged/changed/delivery delayed/received.
- Shipment dispatched/customs delayed/delivered/inspection completed.
- Document uploaded/versioned/published/archived/downloaded.
- Approval assigned/escalated/delegated/decided/completed.
- Report or notification job completed/failed.

Events are in-process domain/application events initially. Celery may handle asynchronous side effects after transaction commit; do not introduce an external event bus.

