# Feature Blueprint: Identity, Master Data, and Tender Intake

## Identity and administration

### Requirements

- FR-001-004: secure login/reset, inactive timeout, successful/failed login history.
- FR-005-009: administrator-managed accounts, deactivation preserving history, profile maintenance.
- FR-010-013: configurable roles/permissions, multiple roles per user, audited permission changes.
- FR-095-100: settings, lookups, document/notification templates, health and operational log access.

### Acceptance

- Disabled users cannot authenticate; password reset is single-use and audited.
- Permission changes affect subsequent authorization and preserve who/what/when.
- Deactivation never breaks historical actor references.
- Configuration changes are validated, permission-gated, versioned/audited where material, and secrets are never returned.

## Customers

### Rules

- Unique customer code and official business name; detect duplicates using name, registration/tax identifiers, and email domain as configured.
- Exactly one customer per tender; only Active customers may be selected for new tenders.
- At least one contact and exactly one primary contact.
- Customers with active tenders cannot be archived; history is retained.

### Minimum capabilities

- Customer list/search, create/edit, verification/activation/archive, contacts, addresses, documents, tender/activity history.
- Lifecycle: Draft -> Pending Verification -> Active -> Inactive -> Archived.
- APIs under `/api/v1/customers`; no physical delete.

## Products

### Rules

- Unique product code; product name unique within manufacturer; exactly one category and unit of measure.
- Only Approved/Active products may enter new tenders.
- Referenced products cannot be deleted; archive prevents new use while history remains.

### Minimum capabilities

- Product/category/manufacturer masters, technical specifications, commercial reference data, regulatory/certificate/catalogue documents, images, lifecycle/history.
- Lifecycle: Draft -> Pending Review -> Approved -> Active -> Inactive -> Archived.
- APIs under `/api/v1/products`, plus category/manufacturer resources.

## Suppliers

### Source-backed minimum

- Register supplier/contact/product relationships and retain RFQ/quotation history (FR-034-037).
- Supplier list/details, contacts, addresses, products, certifications, documents, qualification, preferred status, performance and history are described by the UI specification.
- Only Active and Qualified suppliers can receive an RFQ.

The full lifecycle and performance formula are unresolved; do not infer them from UI labels. See the gap register.

## Tender intake

### Required data

- Unique tender number, title/description, customer, owner, department/business unit/category, source/channel, receipt date, mandatory submission deadline/time/time zone, priority, estimated value/currency, team assignments, items, notes, source documents.
- Tender items include product, tender specification/description, quantity, unit, requested brand/manufacturer and approved alternatives where permitted.

### Rules

- Exactly one customer and one current owner; ownership changes are audited.
- Team roles are explicit and permission-aware.
- At least one approved product before RFQ generation.
- Mandatory documents and approvals before submission.
- Invalid/unauthorized/late transitions are rejected; authorized overrides require reason and audit.
- Archived tender is read-only.

### UI/API

- Dashboard/queue, searchable tender list, create/edit, detail workspace with overview, team, items, RFQs, proposals, samples, approvals, documents, submission/outcome, fulfillment, notes, timeline/history.
- `/api/v1/tenders` plus nested items/team/documents/timeline/history and named lifecycle commands.
- Dashboard includes role-relevant counts, deadlines, approvals, recent activity, awarded/lost and value metrics.

### Acceptance

- Duplicate tender number is impossible under concurrency.
- Missing customer/deadline/owner is rejected.
- RFQ cannot begin without valid items.
- Every transition produces one correct history and audit record.
- Permission tests cover Sales, collaborating team members, management, and administrators.

