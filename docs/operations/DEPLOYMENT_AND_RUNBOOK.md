# Deployment and Operations Runbook

## Runtime

Deploy versioned containers for Nginx/static client, Django ASGI, Celery worker, and optional scheduler. Use managed or separately protected PostgreSQL, Redis, document storage, email delivery, monitoring, and backup facilities. Inject secrets and environment configuration at runtime.

## Release

1. Build immutable images and run CI/security gates.
2. Back up and verify database/storage readiness.
3. Apply backward-compatible migrations before incompatible application changes.
4. Deploy web/workers, run readiness and smoke checks, then enable traffic.
5. Monitor errors, latency, database, queues, worker failures, storage, and business-critical commands.

Rollback uses the prior image when schema remains compatible. Destructive schema changes require an expand/migrate/contract sequence and a specific recovery plan.

## Required procedures before production

Document and rehearse database restore, document-store recovery, secret rotation, compromised-user/session revocation, failed task replay, stuck approval/job investigation, disk/queue saturation, expired certificate, dependency emergency patch, and audit/export evidence retrieval. Health checks must distinguish liveness from dependency-aware readiness.

