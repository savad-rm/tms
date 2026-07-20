# Feature Blueprint: Samples, Labels, and Stickers

This capability is mandatory in the BRD but under-specified in the generated master. Implement only after the gap decisions are approved.

## Samples - source-backed requirements

FR-057-062 require:

- A sample request tied to tender, product, customer, and quantity.
- Dispatch information and receipt confirmation.
- Status tracking: Requested, Approved, Prepared, Dispatched, Delivered, Returned, Cancelled.
- Permanent sample history.

The BRD additionally requires sample tracking, evaluation and approval.

## Proposed boundary for approval

The Samples module should own request, items, custody/movement, dispatch, receipt/return, evaluation, exception and history. It must not become a general warehouse-management system.

Before schema/API work, approve:

- Whether a request can contain multiple products and whether serial/lot/expiry tracking is needed.
- Source/owner of physical inventory and reservation behavior.
- Expected return date, consumable/non-returnable samples, damage/loss, customer acknowledgement and evaluation fields.
- Approval thresholds and responsible Sales/Technical/Warehouse roles.

## Candidate lifecycle pending approval

Requested -> Pending Approval -> Approved -> Prepared -> Dispatched -> Delivered -> Evaluated -> Returned/Completed, with Cancelled and exception states. Do not hard-code this until approved.

## Labels and stickers - BRD-required outputs

- Product labels
- Sample stickers
- Carton/box labels
- Shipment labels
- Tender stickers
- Barcode labels
- QR-code labels

Templates must be configurable and outputs previewable before printing.

## Required design decisions before implementation

- Supported paper/label dimensions, orientation, DPI, and page sheets.
- Browser/PDF printing versus direct printer and any ZPL/other printer-language requirement.
- Barcode symbology and QR payload/security/expiry.
- Template variables and which module owns their authoritative values.
- Batch quantities, copy numbering, reprint reason, void/replacement behavior.
- Approval/signoff and retention of generated files/print history.

## Minimum safe implementation shape after approval

- Versioned label templates with type, dimensions, layout definition, variables, status and preview sample.
- Print job links template version, source entity/version, requested copies, rendered artifact/checksum, actor/time, printer/profile if applicable, result and reprint lineage.
- Rendering executes asynchronously for large batches; every output is deterministic from stored inputs.
- Barcode/QR content is validated and never exposes secrets or unsafe public identifiers.

## Acceptance

- Sample quantity/status/custody history cannot become inconsistent under duplicate actions.
- Overdue/return/evaluation notifications follow approved policy.
- Rendered labels match approved dimensions and remain scannable after printing.
- Reprints are permission-gated and auditable.
- Exact source entity/version is recoverable from each print record.

