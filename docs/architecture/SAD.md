# Software Architecture Description

## Architecture

TMS is a Django modular monolith with a React single-page client. Django REST Framework exposes `/api/v1/`; drf-spectacular generates OpenAPI, Swagger UI, and ReDoc. PostgreSQL is authoritative. Redis provides cache and Celery transport; Celery workers execute email, document generation, exports, and other long tasks.

```mermaid
flowchart LR
  U["Internal user"] --> N["Nginx / HTTPS"]
  N --> W["React web client"]
  N --> A["Django ASGI + DRF"]
  A --> P[(PostgreSQL)]
  A --> R[(Redis)]
  A --> O[(Object/document storage)]
  A --> C["Celery worker"]
  C --> P
  C --> O
  C --> E["Email service"]
```

## Module boundaries

`identity`, `administration`, `audit`, `customers`, `products`, `suppliers`, `tenders`, `rfqs`, `proposals`, `documents`, `approvals`, `samples`, `labels`, `orders`, `shipments`, `closures`, `notifications`, and `reporting` own their data and domain services. Cross-module writes go through application services, not direct view-level model manipulation.

## Request and transaction model

Use Django session authentication and CSRF for the first-party client. Views validate transport shape; domain/application services enforce permissions, invariants, transitions, and atomic transactions. Task publication occurs with `transaction.on_commit`. Transaction-heavy paths remain synchronous. ASGI/async is used for concurrency-friendly endpoints and integrations only where the dependency chain is async-safe.

## Data principles

UUID primary keys; separate atomic human identifiers; UTC storage and configured display time zone; decimal monetary values; database constraints for invariants; explicit status transitions; optimistic conflict handling for contested edits; immutable histories for approvals, submissions, revisions, transitions, and audit.

## Deployment units

Web client/static assets, Django ASGI web process, Celery worker, Celery scheduler where required, PostgreSQL, Redis, reverse proxy, document storage, monitoring, and backup jobs. Local development uses Docker Compose; production configuration is environment-driven with secrets outside source control.

