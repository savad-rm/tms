# Tender Management System - AI Build Handbook

This is the compact, always-loaded instruction file for building the Tender Management System (TMS) from an empty repository through production release. Load only the additional handbook modules required by the current task.

## Product mission

Build a centralized web application for medical-equipment and pharmaceutical trading companies that replaces spreadsheet-driven tender operations and manages the traceable lifecycle from tender receipt through submission, award decision, fulfillment, invoicing, and closure.

## Source precedence

When sources conflict, use this order:

1. Current explicit user decisions and approved change requests.
2. `Business Requirements Document (BRD).pdf`, including its process diagram.
3. Early `BUSINESS_REQUIREMENTS`, `FUNCTIONAL_REQUIREMENTS`, and `NON_FUNCTIONAL_REQUIREMENTS` sections in the legacy master document.
4. Early System, Domain, API, Security, Database, and UI architecture sections when consistent with items 1-3.
5. Module specifications when consistent with items 1-4.
6. This optimized handbook.

The late FastAPI, Angular/Java, Kubernetes/Helm, JWT-only, and multi-tenant SaaS material in the legacy master is non-authoritative generated drift. Do not implement it.

## Approved baseline

- Product: single-organization Tender Management System; approximately 10 concurrent users.
- Architecture: modular monolith with business-domain boundaries; no microservices initially.
- Backend: Python 3.13, Django 5.2 LTS, Django REST Framework, ASGI deployment.
- Frontend: React, TypeScript, Vite, Tailwind CSS, Shadcn UI, Lucide React, React Hook Form, Zod, TanStack Table.
- Data: one PostgreSQL database; Redis is temporary state/cache and Celery broker.
- Background work: Celery for documents, reports, notifications, imports, and other long-running work.
- API documentation: OpenAPI 3 generated from DRF with drf-spectacular; Swagger UI and ReDoc are derived views, not separately maintained specifications.
- Concurrency: use Django async views/ORM/cache/session APIs selectively for I/O concurrency; keep transaction-heavy domain commands synchronous and move long-running work to Celery.
- Production: local Ubuntu server, Docker Compose, Nginx, persistent document storage, HTTPS.
- Browser authentication: Django session authentication with secure cookies and CSRF protection.
- Authorization: RBAC plus object ownership and business-state checks.

Any change to this baseline requires an explicit decision recorded in `ai-handbook/LEGACY_AUDIT.md` or a future ADR.

## Non-negotiable business rules

- Every tender has a unique tender number, exactly one customer, one current owner, and a submission deadline.
- A tender needs at least one approved product before RFQ generation.
- Supplier quotation history is append-only; revisions never overwrite history.
- Published commercial and technical proposal versions are immutable.
- Mandatory approvals must complete before tender submission; bypass requires explicit authority and audit.
- Tender and dependent module status changes must follow defined transitions.
- Critical actions, approvals, permission changes, downloads, and workflow transitions are auditable and immutable.
- Business records are archived instead of physically deleted during normal operation.
- Backend rules are authoritative; frontend validation and hidden controls are UX only.

## Required operating sequence

Before implementation:

1. Identify the governing BR/FR/NFR and relevant feature blueprint.
2. Confirm the requirement is not listed as unresolved in `ai-handbook/LEGACY_AUDIT.md`.
3. Define acceptance criteria, roles, states, data ownership, API contract, UI states, audit events, and failure behavior.
4. Inspect existing modules and reuse established patterns after the repository exists.
5. Produce a small implementation plan and identify cross-module effects.

During implementation:

1. Build vertical slices in dependency order: foundation, data, domain services, API, UI, tests, operations.
2. Keep business logic in backend application/domain services, not React components, serializers, views, Celery tasks, or templates.
3. Keep each module's tables and rules owned by that module; cross-module access occurs through public services/selectors.
4. Make the smallest coherent change. Do not rewrite working code or expand scope without approval.
5. Add tests with the behavior, not afterward as optional cleanup.

Before completion:

- Run applicable formatting, type, lint, unit, integration, API, UI, migration, and deployment checks.
- Verify happy path, validation, permission denial, invalid transition, concurrency/retry, and audit behavior as applicable.
- Review compatibility, security, performance, logs, backups/migrations, and rollback.
- Report checks actually run, assumptions, unresolved risks, and remaining work. Never claim unrun checks passed.

## Context map

| Work | Load |
|---|---|
| Product scope, roles, lifecycle, reports | `ai-handbook/PRODUCT_REQUIREMENTS.md` |
| Architecture, repository structure, stack, deployment | `ai-handbook/ENGINEERING_RULES.md` |
| Domain boundaries, tables, API conventions | `ai-handbook/DOMAIN_BLUEPRINT.md` |
| Authentication, RBAC, documents, audit, security | `ai-handbook/SECURITY_AND_DATA.md` |
| Screens, design system, interaction patterns | `ai-handbook/UI_RULES.md` |
| Build phases, testing, release gates | `ai-handbook/WORKFLOW_AND_QUALITY.md` |
| A particular domain | relevant file under `ai-handbook/features/` |
| Contradictions or missing specifications | `ai-handbook/LEGACY_AUDIT.md` |
| Drafting a new approved specification | `ai-handbook/TASK_BRIEF_TEMPLATE.md` |

Never load the 55,299-line legacy document as a routine prompt. Use it only to verify a precise source section when this handbook lacks a required detail.
