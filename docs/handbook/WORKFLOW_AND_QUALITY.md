# Build Roadmap, Workflow, and Quality Gates

## Delivery strategy

Build a walking skeleton, then complete vertical business slices. Do not build all database tables, all endpoints, or all UI pages in isolation before proving an end-to-end flow.

## Phase 0 - Requirement closure and architecture baseline

- Approve the conflict/gap register, MVP boundary, role/permission matrix, terminology, and process transitions.
- Resolve purchase-order semantics, invoice/payment scope, sample inventory scope, label formats/printers, document storage/retention/malware scanning, currency/tax/rounding, numbering, time zone, branding, and backup objectives.
- Create ADRs only for real decisions: exact pinned versions, repository layout, client server-state approach, document/PDF generator, storage backend, audit diff strategy, and observability stack.
- Define traceability from BR/FR/NFR to feature, endpoint, entity, screen, and tests.

No feature coding begins while a blocking business gap for that feature remains unresolved.

## Phase 1 - Production-shaped foundation

- Repository, Django/DRF, React/Vite/Tailwind/Shadcn, PostgreSQL, Redis/Celery, Docker Compose, Nginx, environment strategy.
- Health endpoints, structured logs/correlation IDs, error format, OpenAPI, CI checks, backup skeleton.
- Session authentication, password reset, user/profile, RBAC, login history, base audit mechanism.
- Shared UI shell, routing, protected routes, design tokens, form/table/feedback primitives.
- Smoke test through Nginx to authenticated API and database.

## Phase 2 - Master data and tender intake

- Administration lookups/templates and organization structure needed by workflows.
- Customers, products/categories/manufacturers, suppliers/contacts/qualifications/certifications.
- Tender registration, team assignment, items, deadlines, source documents, notes, timeline, search, and dashboard.
- Import only if explicitly prioritized; otherwise defer bulk import until basic correctness is stable.

Exit: Sales can register a valid tender with customer, team, approved items, deadline, documents, and audit history.

## Phase 3 - Sourcing

- RFQ creation from tender items, supplier eligibility, approval if configured, invitations, issue/send, reminders.
- Versioned quotations with line-level prices/terms/lead time, negotiation history, comparison, and supplier selection.

Exit: Procurement can issue RFQs, receive revisions, compare traceably, and select source quotations without overwriting history.

## Phase 4 - Proposal preparation

- Commercial costing and customer price, freight/customs/tax, discounts, margin controls, terms, versioning, PDF output.
- Technical compliance matrix, product specifications, documents/certificates/catalogues, deviations, versioning, PDF output.
- Cross-proposal consistency and complete submission package preview.

Exit: Approved immutable commercial and technical versions can be assembled into the tender package.

## Phase 5 - Samples, labels, and approvals

- Sample requests, authorization, preparation, dispatch, receipt/return, evaluation, overdue tracking.
- Configurable label/sticker templates and controlled print jobs with preview/reprint audit.
- Configurable versioned approval definitions, Sales/Technical/Finance/GM/MD baseline route, decision, rejection, delegation, SLA/escalation, notifications.

Exit: Required samples/labels are traceable and mandatory approvals block submission correctly.

## Phase 6 - Submission and outcome

- Submission validation, package version lock, channel/date/time/acknowledgement, amendments if approved.
- Client evaluation, awarded/not-awarded decision, reason, outcome reports.

Exit: Submission and customer decision are immutable, auditable, and drive only permitted next states.

## Phase 7 - Post-award fulfillment

- Purchase-order model after semantic confirmation, approvals, issue/acknowledgement, lines/schedules, partial delivery, change orders, receipts.
- Shipment planning, packing, carrier/container/customs, milestones, inspection/non-conformance, proof of delivery.
- Invoice/submission/payment evidence at approved scope and final project closure.

Exit: An awarded tender reaches closed with quantities and documents reconciled, or a not-awarded tender closes with reason.

## Phase 8 - Reporting, operations, and launch

- Minimum BRD reports first, then approved KPIs/dashboards, exports, schedules, and permission tests.
- Monitoring/alerts, backup/restore rehearsal, log retention, capacity/performance/security/accessibility testing.
- Data migration/import rehearsal where historical spreadsheets are included.
- UAT with each role, operator runbooks, production deployment, rollback rehearsal, and launch support.

## Feature workflow

1. Select approved requirement IDs and acceptance criteria.
2. Confirm actor, permission, owner, state/guards, data, API, UI, audit, notification, async, and report effects.
3. Write migration/model constraints and domain tests first where practical.
4. Implement service/selectors, then API, then UI, then async side effects.
5. Run focused tests and complete the traceability entry.
6. Review security, compatibility, performance, failure/retry, logs, deployment, and documentation.

## Test layers

- Unit: calculations, numbering, validators, state transitions, permission rules, template variables.
- Model/database: constraints, transactions, archive behavior, concurrency/version checks, migrations.
- Service: each business command, negative path, audit record, and after-commit side effect.
- API: authentication, CSRF, permissions, shapes, status codes, pagination/filter/sort, idempotency, uploads.
- Integration: PostgreSQL, Redis/Celery, storage, SMTP adapters, generated PDF/Excel/labels.
- Frontend: components, forms, tables, permissions, state handling, accessibility.
- E2E: role-based lifecycle from intake to submission and both outcome branches; post-award fulfillment.
- Operational: Compose deployment, migrations, backup/restore, health/alerts, performance, security scanning.

## Definition of done

- Requirement and acceptance criteria are traceable and satisfied.
- Business guards exist in backend and database constraints where appropriate.
- Relevant happy, failure, permission, state, retry/concurrency, and audit tests pass.
- API/OpenAPI and UI behavior are consistent and accessible.
- Generated documents/labels/reports are visually and numerically verified.
- Migration, configuration, deployment, monitoring, backup, and rollback impact is addressed.
- No secrets, temporary artifacts, unrelated changes, false claims, or undocumented decisions.

