# Security, Authorization, Documents, and Audit

## Authentication baseline

- Initial browser authentication uses Django session authentication, not JWT.
- Use secure, HTTP-only, same-site cookies; HTTPS is mandatory in production.
- CSRF protection remains enabled for unsafe methods.
- Record successful and failed logins; apply configurable inactive-session timeout and rate limiting/lockout controls.
- Passwords use Django's approved password hashing and configurable password policy. Password reset tokens are single-use, time-limited, and never logged.
- JWT/OAuth2/SSO is future integration work requiring an ADR and explicit requirements.

## Authorization model

Use RBAC with business-action permissions, object ownership, and state guards.

Examples:

```text
tender.create, tender.view, tender.edit, tender.assign_team
tender.submit, tender.record_outcome, tender.override_deadline, tender.archive
supplier.manage, rfq.issue, quotation.record, quotation.select
commercial.edit, commercial.view_cost, commercial.approve_discount
technical.edit, technical.approve_deviation
approval.decide, approval.delegate, approval.configure
sample.manage, label.print, purchase_order.issue, shipment.update
report.execute, report.export, audit.view, administration.configure
```

- Permissions describe business actions, not UI components.
- Backend enforcement is mandatory; disabled/hidden UI controls are only usability.
- Querysets/selectors filter unauthorized records before serialization.
- Denied access does not reveal protected record existence unnecessarily.
- High-risk overrides require a specific permission, reason, and immutable audit event.
- Users may not approve their own requests unless an approved workflow definition explicitly permits it.

## Trust-boundary controls

- Validate type/shape at serializers, business rules at services, and durable invariants in the database.
- Use ORM/parameterized queries and destination-appropriate output encoding.
- Do not concatenate untrusted values into SQL, templates, file paths, commands, HTML, URLs, or generated expressions.
- Rate-limit login, password reset, upload, search, report generation, document generation, and printing as needed.
- Use explicit timeouts and safe retry policies for SMTP, storage, and other external calls.

## Document security and versioning

Every document has:

- UUID and human-readable document number where needed.
- Category, business owner/entity relationship, module, uploader, timestamps, original filename, safe storage key, MIME type, size, checksum, and status.
- Append-only versions; published/submitted versions are immutable.
- Permission-aware preview/download and a complete download audit.
- Archive/retention behavior; normal physical deletion is prohibited.

Uploads must enforce:

- Configurable size and allowlisted content types verified beyond filename/extension.
- Normalized display name and generated storage key; no user-controlled filesystem path.
- Protection from traversal, dangerous archives, executable content, and unsafe inline rendering.
- Storage outside publicly executable paths; downloads use authorized application responses or short-lived protected URLs.
- Malware scanning is a planned security control; production acceptance must explicitly decide whether it is required at launch.

Use Django's storage abstraction. Initial storage may be a protected persistent volume; future object storage must not change business interfaces.

## Sensitive and commercial data

- Commercial costs, supplier quotations, margins, discounts, management comments, credentials, and audit data require least-privilege access.
- Return only needed fields. Separate permission for viewing internal cost/margin from customer-facing selling price.
- Never log passwords, sessions, CSRF tokens, reset tokens, secrets, complete quotation/proposal payloads, or unnecessary personal data.
- Secrets are injected via protected environment/secret files and never committed or placed in frontend bundles.
- Test fixtures use synthetic data only.

## Audit model

Audit records are append-only and store:

- Actor and effective role/permission context.
- Action and target entity/type/ID/business number.
- Timestamp, correlation ID, request source/IP where appropriate.
- Previous and new value or a safe structured diff for critical changes.
- Previous/new state and mandatory business reason for transitions, rejection, override, cancellation, archive, and restore.
- Outcome (success/failure) for security-sensitive operations.

Audit at minimum:

- Authentication and password/security changes.
- User, role, permission, workflow, lookup, template, and configuration changes.
- Tender creation, assignment, critical edit, transition, submission, outcome, cancellation, closure, archive.
- Quotation/proposal version and price/margin/discount changes.
- Approvals, rejections, delegation, escalation, and bypass/override attempts.
- Document upload/version/publish/download/archive.
- Purchase-order, shipment, inspection, invoice, and closure changes.
- Report exports containing business data.

Do not use ordinary application logs as the audit ledger. Audit writes participate safely in the business transaction or an equally reliable pattern.

## Security verification gate

- Positive and negative authentication tests.
- Permission and object-ownership tests for each protected command/query.
- CSRF and secure-cookie configuration tests.
- Invalid transition, self-approval, deadline override, and archived-record mutation tests.
- File upload type/size/path/authorization tests and protected download tests.
- Sensitive-field response/log review.
- Dependency, secret, static, and container scanning before production.

