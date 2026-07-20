# ADR-0001: Django modular monolith

**Status:** Accepted  
**Decision:** Use Django 5.2 LTS, DRF, PostgreSQL, Redis/Celery, and React/TypeScript.

The application is enterprise workflow software with strongly related transactional modules and a small initial user base. A modular monolith minimizes operational complexity while preserving domain boundaries. Django supplies mature authentication, authorization, ORM, migrations, security middleware, and administration. DRF plus drf-spectacular supplies versioned REST/OpenAPI documentation.

Run under ASGI, but use async selectively. Django transactions and transaction-heavy services remain synchronous; Celery handles durable long work. Module ownership, service boundaries, and internal events make later extraction possible if measured scale justifies it.

