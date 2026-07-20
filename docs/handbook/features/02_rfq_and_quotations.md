# Feature Blueprint: RFQ, Quotations, and Supplier Selection

## Purpose

Enable Procurement to request, record, revise, compare, negotiate, and select supplier quotations for tender items without losing source history.

## Requirements

- FR-038: create RFQs.
- FR-039: invite multiple suppliers.
- FR-040: record responses.
- FR-041: compare quotations.
- FR-042: retain RFQ history permanently.

## Lifecycle

Draft -> Supplier Selection -> Pending Approval (when configured) -> Approved -> Issued -> Supplier Response -> Quotation Evaluation -> Negotiation -> Supplier Selected -> Closed -> Archived.

## Rules

- Each RFQ belongs to one tender and contains at least one tender item.
- Only Active/Qualified suppliers are eligible.
- Closing deadline is mandatory. Late quotation inclusion needs explicit approval and audit.
- Suppliers may have multiple revisions; never overwrite. Only a selected/approved current revision participates in proposal sourcing.
- Supplier selection occurs only after evaluation. Closed RFQ is read-only.
- Every invitation, receipt, revision, negotiation, inclusion/exclusion, comparison decision, and selection is auditable.

## Data blueprint

- RFQ header: number, tender, type, owner, issue/closing dates, currency/terms defaults, status, approval reference.
- RFQ items: tender item, requested quantity, specification, unit, required delivery/lead date.
- Invitations: supplier, contacts/channel, sent/reminder timestamps, delivery status.
- Quotation header/revision: supplier, RFQ, revision, received date, validity, currency, payment/delivery terms, lead time, attachments, late flag/approval, status.
- Quotation lines: RFQ item, offered product/manufacturer/model, quantity, unit price, discount/tax/freight if supplied, line total, lead time, compliance/deviation, notes.
- Negotiation entries and selection recommendation/decision with reason.

Currency comparison must not fabricate exchange rates. Preserve source currency and use only an approved locked conversion policy.

## API/UI

- RFQ list/create/detail; supplier selection, items, invitations, quotations, negotiation, comparison, timeline/history.
- Commands: approve/issue/record-quotation/revise/include-late/select-supplier/close/archive.
- Comparison matrix aligns each RFQ item across suppliers and shows price, normalized price only when approved, lead time, terms, validity, compliance/deviations, and source revision.
- Never expose one supplier's quotation to another; initial release has no supplier portal unless approved.

## Async and notification

- Email generation/delivery, reminders, bulk comparison export, and large document processing use Celery.
- Notifications: RFQ issued, reminder due, response received/revised, deadline reached, evaluation ready, supplier selected.

## Acceptance

- Cannot issue an empty RFQ or invite an ineligible supplier.
- Duplicate deliveries/retries do not create duplicate invitations or revisions.
- Previous quotation revisions remain retrievable and immutable.
- Comparison totals reproduce source lines and approved calculations exactly.
- Selection records the winning source revision and business rationale.

