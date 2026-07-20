# UI/UX and Design System

TMS is a desktop-first enterprise productivity application. Optimize for speed, clarity, consistency, accessibility, and dense business workflows rather than decorative effects.

## Approved UI stack

- React + TypeScript + Vite.
- Tailwind CSS with centralized semantic design tokens.
- Shadcn UI primitives and Lucide React icons.
- React Hook Form + Zod for forms.
- TanStack Table for complex tables.
- No Angular, Bootstrap, or additional component/icon system without an ADR.

## Application shell

```text
Top bar: product identity, global search/quick access, notifications, user menu
Sidebar: permission-aware primary modules
Page header: breadcrumb, title, status/context, primary action
Toolbar: search, filters, saved views where approved, export/print actions
Content: cards/forms/tables/tabs/timelines
Feedback: inline validation, loading/progress, toast; dialogs only for focused decisions
```

Primary navigation groups:

- Dashboard
- Tenders
- Customers, Products, Suppliers
- RFQs
- Commercial Proposals, Technical Proposals
- Samples and Labels
- Approvals
- Purchase Orders, Shipments
- Documents
- Reports
- Administration (permission-gated)

## Design language

- Light theme is the initial production default; dark-mode readiness is architectural, not a launch blocker unless approved.
- Font stack: Inter, system-ui, sans-serif.
- Neutral surfaces dominate; semantic colors communicate status/action.
- Central token categories: primary/secondary/neutral/semantic colors, typography, spacing, radius, border, shadow, motion, and z-index.
- Spacing scale: 4, 8, 12, 16, 20, 24, 32, 40, 48, 64.
- Use a restrained radius/elevation hierarchy and consistent icons. Icons support labels rather than replace them.
- Exact brand color values are not specified by the source documents. Define them only after user/brand approval; do not invent a permanent palette.

## Responsive and accessibility baseline

- Full support: 1920x1080, 1600x900, 1440x900, and 1366x768.
- Limited operational tablet support; native/mobile workflows are out of initial scope.
- Keyboard access, logical focus order, focus return, visible focus, labels, semantic controls, sufficient contrast, and non-color status cues are mandatory.
- Support reduced motion and do not use animation that delays work.

## Screen families

Every major module normally provides only the screens its workflow needs from these families:

- Dashboard/queue with permission-aware KPIs and urgent work.
- Searchable, sortable, paginated list with saved filters only when approved.
- Create/edit form divided into logical sections.
- Detail workspace with overview, related records, documents, timeline/history, and module-specific tabs.
- Comparison workspace for quotations/proposal versions.
- Approval inbox/detail/decision panels.
- Print/preview/export workspace for proposals, reports, labels, and documents.
- Administration editors for lookups, templates, workflow definitions, users/RBAC, and configuration.

Do not build every generic screen listed in the legacy module prose automatically. Build screens justified by acceptance criteria and user workflow.

## Forms

- Show required fields and actionable inline errors; preserve safe input after recoverable failure.
- Use search/select controls for large customer/product/supplier sets; do not load unbounded options.
- Use stepper or sections only when it improves a genuinely long workflow.
- Disable duplicate submission while saving and show clear progress for asynchronous generation/upload.
- Warn before losing unsaved changes.
- Currency, unit, quantity, dates/times, and percentages display and validate consistently.

## Tables and comparisons

- Server-side pagination/filtering/sorting for large data.
- Stable columns, sticky headers where useful, clear empty/loading/error states, and permission-aware actions.
- Bulk actions require explicit selection and confirmation when state-changing.
- Quotation comparison aligns supplier, item, currency-normalized price (when conversion is approved), lead time, payment terms, validity, and deviations without hiding source values.
- Internal cost/margin columns are permission-sensitive.

## Workflow and status UI

- Display current state, allowed next actions, blocked requirements, owner/team, deadline, and overdue risk.
- Timeline shows state changes, actor, time, reason, and linked artifact/version.
- Approval decisions require comments when rejecting and whenever policy requires.
- Submitted/approved/archived records visibly indicate read-only status and offer version/amendment actions only when permitted.

## Async and feedback states

Every changed interaction handles:

- Initial/loading and skeleton/progress where appropriate.
- Empty state with permitted next action.
- Success confirmation and resulting record/version.
- Field and business validation errors.
- Permission denial without information leakage.
- Recoverable network/server failure and retry.
- Background queued/running/completed/failed state.
- Duplicate-click prevention and safe cancellation where supported.

## Visual verification

- Review representative desktop widths, keyboard flow, long text, large tables, empty/error/loading states, dialogs, print/PDF preview, and permission variants.
- Compare repeated actions across modules for identical terminology and behavior.
- Test generated PDFs and labels separately from on-screen layouts.
- Do not approve UI completion based only on a successful TypeScript build.

