# ADR 0003: Separate Customer and Supplier Orders

## Status

Accepted for the post-award implementation slice.

## Context

The source material uses “purchase order” for both the commitment received from a customer after award and the procurement commitment issued to a supplier. Combining these meanings would make ownership, approval, pricing, evidence, and shipment quantities ambiguous.

## Decision

- `CustomerOrder` records the customer purchase order received against an awarded tender.
- `SupplierOrder` records a supplier purchase order issued to an active supplier.
- Every supplier-order line references one customer-order line.
- Every shipment line references one supplier-order line.
- Cumulative customer-order, supplier-order, shipment, invoice, and payment quantities or amounts are checked under database locks.
- TMS records external invoice and payment evidence; it does not act as a general ledger or claim to generate the legal invoice.

## Consequences

The two commercial directions remain explicit and auditable. Multi-source procurement and partial shipments are supported without losing the originating customer commitment. A future accounting integration can map each side independently.
