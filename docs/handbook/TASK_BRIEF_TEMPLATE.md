# Feature/Task Brief Template

Use this before implementing a non-trivial vertical slice. Keep it short and link to approved artifacts rather than copying handbook prose.

```markdown
# <Feature or slice>

## Traceability
- BRD process step(s):
- Business rule(s): BR-___
- Functional requirement(s): FR-___
- Non-functional requirement(s): NFR-___
- Approved decision/gap resolution:

## Outcome and scope
- User/business outcome:
- In scope:
- Out of scope:

## Actors and authorization
- Primary actor/owner:
- View/create/edit/command permissions:
- Object ownership/state restrictions:
- Override/bypass authority and audit reason:

## Workflow
- Preconditions:
- Initial state:
- Allowed commands/transitions:
- Guards and mandatory data/documents/approvals:
- Success state:
- Failure/retry/cancellation behavior:

## Contracts
- Owning module:
- Data/entities/constraints/migration:
- API request/response/error/idempotency:
- Cross-module service/event effects:
- Celery/background behavior:
- Audit events:
- Notifications:
- Report/dashboard impact:

## UI
- Route/screens/components:
- Loading/empty/success/validation/error/forbidden states:
- Read-only/locked/version behavior:
- Accessibility/responsive/print requirements:

## Acceptance criteria
- [ ] Given <state/actor>, when <command>, then <observable result>.
- [ ] Invalid data/state/permission is rejected without partial effects.
- [ ] History/audit/version/result is correct under retry and concurrency.

## Verification
- Unit/domain:
- Database/migration:
- API/security:
- Async/integration:
- Frontend/accessibility:
- E2E/visual/generated artifact:
- Deployment/operations:

## Open decisions
- <Only unresolved decisions that can change implementation.>
```

Do not start implementation while a listed open decision is blocking. A brief may clarify a requirement but may not invent or silently expand product scope.

