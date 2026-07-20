# Test Strategy

Each slice has a testing pyramid: fast domain/unit tests, API/service integration tests against PostgreSQL semantics, and a small number of end-to-end critical journeys. Contract/schema, migration, permission matrix, accessibility, performance, and security checks complement functional tests.

Critical journeys are sign-in/RBAC, tender registration and item approval, RFQ/quotation revision, proposal approval/submission, outcome branches, and award fulfillment/closure. Tests cover authorized success, invalid data, unauthorized/forbidden access, invalid transitions, duplicate retries, concurrent updates, audit evidence, and task failure/retry.

CI gates formatting/lint/type checks, tests, migration consistency, OpenAPI generation/validation, frontend production build, dependency vulnerability policy, and secret scanning. Release evidence includes restore testing and a risk-based smoke test in the target environment.

