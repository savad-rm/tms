# Feature Blueprint: Dashboard, Reporting, Audit, and Operations

## Dashboard

FR-014-017 require an authenticated, permission-aware dashboard with current data and date filtering.

- Role queues: owned tenders/deadlines, RFQs/responses, proposal work, approvals, samples, POs/shipments, failed jobs.
- Management KPIs: tender status/value, award ratio, preparation duration, supplier response, proposal revisions/approval time, pending approvals/SLA, shipment delay, user adoption.
- Widgets link to the exact permission-filtered records behind the number.

Do not copy business data into an unaudited dashboard store prematurely. Optimize queries/read models after measurement.

## Reports

### Mandatory BRD reports

- Tender Status
- Supplier Report
- Quotation Comparison
- Award Ratio
- Sales Report
- Pending Samples
- Shipment Report
- Print Report

### Functional rules

- FR-081-087: configurable reports, filtering, sorting, PDF/Excel/CSV export, current data, date ranges and permissions.
- Reports are read-only and never mutate domain data.
- Report execution records parameters, requester, time, result, row count/artifact and source/as-of policy.
- Large exports and scheduled reports run in Celery with progress/failure visibility.
- Historical reproducibility requires saved parameters and immutable source/version references or an explicitly approved snapshot policy.

Report designer/dashboard designer/KPI formula builders are generated overreach unless prioritized. Build fixed BRD reports first.

## Audit search

- FR-091-094 require immutable, searchable audit logs with actor, time, action, entity, before/after and IP where appropriate.
- Only authorized auditors/admins can search; audit export is itself audited.
- UI supports entity/business number, actor, action, date, module and correlation filters without exposing sensitive values.

## System administration

- Users/RBAC, organization/business units/departments as needed, master lookups, document/notification/proposal/label templates, workflow definitions, non-secret configuration, scheduled jobs and system health.
- Feature flags and maintenance mode are optional operational features, not business requirements; implement only when justified.
- Secret values are managed outside normal configuration UI.

## Monitoring

Monitor:

- HTTP availability, error/latency, authentication failures.
- PostgreSQL health, connections, storage and backup status.
- Redis health and Celery queue depth/worker heartbeat/failures.
- Document storage capacity/read/write health.
- CPU, memory, disk, container restarts, certificate expiry.
- Scheduled jobs, report/notification/document-generation failures.

Critical alerts must be actionable and must not include sensitive payloads.

## Backup and recovery

- Automated PostgreSQL and document/config backup with an off-host copy.
- Defined retention, encryption, success/failure alerting and periodic restoration test.
- Restore procedure covers database, documents, environment configuration, images and migrations.
- RPO/RTO remain unresolved and must be approved before production.

## Launch acceptance

- Mandatory reports reconcile to controlled source queries and sample manual calculations.
- Permission filters apply to dashboard, report, export and audit results.
- Standard report meets <=10-second normal target or becomes asynchronous with clear status.
- Monitoring detects intentionally simulated failures.
- Backup restore is rehearsed into an isolated environment and verified.

