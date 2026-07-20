# UX Specification

The UI is a calm, dense-but-readable enterprise workspace. It uses one consistent design system, responsive desktop layouts, restrained color, clear hierarchy, and progressive disclosure. Status is never communicated by color alone.

## Application shell

Persistent permission-aware navigation, global search/command access, page title and breadcrumbs, notifications, help, and user menu. Core pages use a clear primary action, contextual secondary actions, and a right-side detail/activity area only where it improves workflow.

## Interaction standards

- Lists support server pagination, search, saved filters later, sortable columns, meaningful empty/error/loading states, row keyboard access, and preserved navigation state.
- Forms group related fields, label required/optional status, validate inline and on submit, preserve safe drafts, warn on unsaved changes, and focus the first error.
- Destructive or irreversible actions require consequence text and appropriate confirmation. Lifecycle commands show guard failures and next actions.
- Long work returns immediately to a visible job/progress state; no indefinite spinner.
- Tables, forms, dialogs, menus, and notifications meet keyboard/focus expectations and WCAG 2.2 AA-oriented contrast.

## Performance perception

Use route splitting, bounded bundles, server pagination/filtering, cached read-only reference data, skeletons for predictable layouts, optimistic UI only for safely reversible actions, and explicit conflict handling.

