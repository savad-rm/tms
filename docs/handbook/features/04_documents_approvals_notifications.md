# Feature Blueprint: Documents, Approvals, and Notifications

## Document management

### Requirements

FR-051-056 require centralized, categorized, searchable, permission-aware documents with metadata and version history.

### Minimum behavior

- A document belongs to at least one valid business entity and records module, category, uploader, upload time, display name, MIME, size, checksum and version.
- Uploading a changed file creates a new version; no overwrite. Published/submitted versions are immutable.
- Search by tender/customer/supplier/product/type/date/uploader subject to permissions.
- Preview/download is protected and audited. Archive replaces normal deletion.
- Categories and retention rules are configurable.

Check-in/out, OCR, advanced folder trees, disposal automation and object storage are not launch requirements until explicitly approved.

## Approval workflow

### Requirements

FR-063-070 require configurable multi-level workflows, code-free configuration, approve/reject, mandatory rejection comment, immutable history, notifications, authorized delegation, and dashboard inbox.

### Baseline

- Versioned workflow definitions specify entity type, trigger, conditions, ordered/parallel levels, assignee rule, SLA/escalation, delegation policy and self-approval policy.
- BRD baseline route: Sales -> Technical -> Finance -> GM -> MD, but configuration determines applicable levels.
- Running instances stay on the definition version on which they started.
- Each step records assignee, decision, comment, timestamp, delegation/escalation and correlation.
- Approved/rejected/completed instances are read-only. Amendments follow a defined reapproval policy.

### API/UI

- My approvals/inbox, approval detail with source artifact/version, decision panel, history; admin definition list/designer/versioning; delegation and escalation monitor.
- Commands approve/reject/delegate/cancel only through service guards and idempotency protection.

## Notifications

### Requirements

FR-088-090 require business notifications, in-app/email channels, and history.

### Rules

- Notifications originate from a committed business event and an approved template/version.
- Track recipient, channel, priority/category, rendered subject/body, related entity, queued/attempt/delivery/read/archive status.
- Bounded automatic retry for transient delivery failures; terminal failure remains visible to authorized operators.
- User preference may override defaults only where policy permits; mandatory/security notifications cannot be silently disabled.
- Do not duplicate messages when event/task retries.

### Event examples

- Deadline/reminder, approval assigned/decided/escalated, RFQ issued/response received, proposal ready/rejected, sample overdue, award outcome, PO/shipment delay, report ready/failed.

## Acceptance

- Unauthorized document metadata/download is inaccessible.
- Version/download/audit records stay consistent under retries.
- Self-approval, bypass, delegation and SLA rules have negative tests.
- A transaction rollback emits no notification; retry emits no duplicate notification.
- Email failure does not roll back the completed business transaction and remains operationally visible.

