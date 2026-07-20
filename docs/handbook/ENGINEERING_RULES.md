# Architecture and Engineering Rules

## Resolved architecture

TMS is a modular monolith: one backend deployment and one PostgreSQL database with strict logical module ownership. This matches the expected single organization, local deployment, approximately ten concurrent users, and low operational complexity.

Do not introduce microservices, Kubernetes, distributed databases, or multi-tenant abstractions in the initial release. A future need must be demonstrated and approved through an ADR.

```text
Browser -> Nginx/HTTPS -> React static application
                         -> Django/DRF API -> PostgreSQL
                                            -> Redis -> Celery workers/beat
                                            -> persistent document storage
                                            -> SMTP
```

## Approved stack

| Layer | Baseline |
|---|---|
| Language/backend | Python 3.13, Django 5.2 LTS, Django REST Framework |
| Web runtime | Django ASGI served behind Nginx; production worker/process configuration is recorded in an ADR |
| Frontend | React, TypeScript, Vite |
| UI | Tailwind CSS, Shadcn UI, Lucide React |
| Forms/data grids | React Hook Form, Zod, TanStack Table |
| Persistence | PostgreSQL and Django migrations |
| Async/cache | Celery, Redis, Celery Beat where scheduling is required |
| Production | Ubuntu Server, Docker, Docker Compose, Nginx |
| Primary integrations | SMTP and persistent document storage |

Pin exact compatible minor/patch versions when scaffolding and record them. Do not replace an approved technology merely because another is newer.

## Target repository structure

```text
tms/
  backend/
    config/                 # settings, root URLs, ASGI/WSGI, Celery
    apps/                   # one Django app/package per business module
    common/                 # small shared primitives, not a dumping ground
    manage.py
    pyproject.toml
    tests/
  frontend/
    src/
      app/                  # bootstrap, routes, providers
      features/             # business-domain UI
      components/           # genuinely reusable UI
      lib/                  # API client and utilities
      styles/               # design tokens and global styles
      types/
    package.json
  infrastructure/
    docker/
    nginx/
    backup/
    monitoring/
  docs/
    adr/
    api/
    operations/
    requirements/
  compose.yaml
  .env.example
  README.md
```

Do not create every directory before it has a consumer. Keep the shape predictable and evolve it deliberately.

## Backend module pattern

Each business module owns its models, migrations, rules, services, permissions, API, tasks, events, and tests.

```text
apps/tenders/
  models.py
  services.py              # commands, transactions, business workflows
  selectors.py             # permission-aware read/query operations
  permissions.py
  api/
    serializers.py
    views.py
    urls.py
  tasks.py                  # thin Celery entry points delegating to services
  events.py
  tests/
  migrations/
```

Split files/packages when complexity requires it; do not enforce arbitrary line limits.

- Views handle HTTP and delegate.
- Serializers validate transport shape; business rules remain in services/domain logic.
- Services own transactions and state transitions.
- Selectors centralize complex, permission-aware reads.
- Models enforce durable invariants and persistence constraints without accumulating orchestration.
- Celery tasks are idempotent adapters; they do not become a second business layer.
- Cross-module writes use the owning module's public service, never another module's table directly.

## Frontend pattern

Organize UI by business feature. Route pages orchestrate feature components; API access uses a centralized typed client. Do not place business authority in React.

- Keep server state, shared client state, and local component state distinct.
- Do not add an unapproved global-state/data-fetching library during scaffolding; choose and record it when the first real need exists.
- Generate or maintain API types from the approved OpenAPI contract where practical.
- Use shared components and tokens; avoid feature-local copies of common tables, dialogs, form controls, or feedback patterns.

## API rules

- Base path `/api/v1/`; plural resource nouns; business actions use explicit subresources/actions when state changes cannot be represented as CRUD.
- Django session cookie authentication for the browser; CSRF required for unsafe methods.
- Every protected request performs authentication, permission, object ownership, and business-state checks.
- Use typed request/response serializers; never expose Django models accidentally.
- Standard errors contain stable code, human message, correlation ID, and field details when applicable; never include stack traces.
- Use correct HTTP semantics: 200/201/202/204, 400 shape/validation, 401 unauthenticated, 403 forbidden, 404 hidden/not found, 409 state conflict, 422 business validation when consistently adopted.
- Paginate collections; whitelist filters/sorts; never return unbounded lists.
- Generate a correlation ID when absent and propagate it to logs, Celery tasks, and audit events.
- Use idempotency protection for retry-prone creation/generation/submission operations.
- Generate OpenAPI documentation from code and keep it testable.
- Use drf-spectacular as the OpenAPI 3 generator, exposing permission-controlled schema, Swagger UI, and ReDoc endpoints. Treat schema warnings and unintended contract drift as CI failures.

## Data and transaction rules

- One PostgreSQL database, default `public` schema initially; logical ownership is by module.
- Aggregate roots use UUID surrogate primary keys; business numbers/codes remain separate unique identifiers.
- Use timezone-aware timestamps and a single configured timezone policy.
- Money uses explicit currency and `NUMERIC`, never binary floating point. Rounding policy must be approved before pricing implementation.
- Quantity/measurement precision is explicit and unit-aware.
- Every business table includes created/updated actor/time metadata and an archive/soft-delete mechanism where applicable.
- Audit logs are append-only and never soft-deleted.
- Foreign keys, uniqueness, check constraints, and justified indexes enforce durable invariants.
- Migrations are forward-reviewed, reversible where feasible, backed up, and never edited after application.
- No long-running I/O inside a transaction. Use `transaction.on_commit` before publishing tasks/events.
- Use optimistic locking/version checks for records exposed to concurrent edits or approvals.

## Background work

Use Celery for PDF/Excel generation, proposal packages, label batches, email, notifications, scheduled reminders/reports, imports, and other tasks that may exceed an interactive request.

Every task defines:

- Idempotency key and duplicate behavior.
- Bounded retries with backoff only for retryable failures.
- Timeout and failure state.
- Progress/status visible to the user when relevant.
- Correlation and actor context.
- Safe handling when the source record changes before execution.

## Async policy

- Run Django through ASGI so async-capable paths do not require a later deployment redesign.
- Use async views only when they await meaningful concurrent I/O such as external HTTP/storage calls, streaming, or long-lived connections.
- Use Django's async ORM/cache/session/auth APIs where supported and where the full middleware/dependency path remains async-safe.
- Keep multi-write transactional domain commands in a single synchronous service function. Django async transactions are not the baseline; cross the sync/async boundary once rather than per query.
- Never call blocking code directly from an async view. Do not mark ordinary database CRUD async merely for appearance.
- Use Celery—not a request coroutine—for PDF/Excel generation, email batches, imports, scheduled jobs, retries, and work that must survive client disconnects or process restarts.
- Prove performance with query counts, indexes, caching, payload limits, browser profiling, and load tests. Async is one tool, not a substitute for efficient data access.

## Initial production deployment

- Docker Compose services: Nginx, frontend/static assets, Django/Gunicorn, Celery worker, Celery Beat when needed, PostgreSQL, Redis, and backup job/tooling.
- Persistent volumes for PostgreSQL and documents; backup copies stored separately from the primary server.
- Environment files contain configuration references, never committed production secrets.
- Health checks cover application, database, Redis, Celery queue/worker, disk, and storage.
- Use least-privilege containers, fixed image versions, resource limits, log rotation, controlled migrations, and a documented rollback.
- Kubernetes/Helm is a future option only, not an initial deliverable.

## Engineering discipline

- Prefer the simplest implementation satisfying approved requirements.
- No speculative abstractions, unused extension points, or premature distributed patterns.
- No unrelated refactoring, dependency upgrade, formatting churn, or stack change during feature work.
- Comments explain business intent or non-obvious constraints.
- A breaking API/data/workflow change requires impact analysis and an explicit migration plan.
