# Feature Blueprint: Outcome, Purchase Orders, Shipments, Invoice, and Closure

## Tender outcome

- After submission, record Client Evaluation and one authorized outcome: Awarded or Not Awarded.
- Store decision date, customer reference/evidence, award value/scope where applicable, actor, reason/comment and documents.
- Not Awarded requires a controlled loss reason and closes the tender branch without fulfillment.
- Awarded enables post-award records; outcome correction requires elevated permission, reason and audit.

## Purchase orders

The source documents conflict on whether the PO is received from the customer or issued to a supplier. This is resolved by ADR 0003: customer orders represent received customer POs and supplier orders represent issued procurement commitments.

Source-backed capabilities include:

- FR-071-075: register PO, link to awarded tender, maintain lifecycle, attach documents, retain history.
- Header/lines, supplier, currency/pricing, taxes, payment terms, delivery schedule, acknowledgement, partial delivery, change order, goods receipt.
- Approval before supplier issuance, acknowledgement before shipment planning, approved PO immutability with controlled change orders.

Candidate lifecycle from the module spec: Draft -> Pending Approval -> Approved -> Issued -> Supplier Acknowledged -> Partially Delivered -> Fully Delivered -> Completed -> Closed -> Archived.

## Shipments

### Requirements and rules

- FR-076-080: shipments tied to one or more purchase orders as approved, milestone tracking, documents, permanent history.
- A PO may have multiple shipments; shipped quantity cannot exceed outstanding ordered quantity.
- Status derives from validated milestone commands, not arbitrary client assignment.
- Inspection precedes acceptance; rejected goods create a non-conformance record if this capability is approved.
- Completed shipment is immutable.

### Capabilities

- Planning and lines, carrier, container, packing, dispatch, customs documents/status, in-transit milestones, delivery, inspection, exceptions, proof of delivery.
- Candidate lifecycle: Draft -> Planned -> Approved -> Ready for Dispatch -> Dispatched -> In Transit -> Customs Clearance -> Delivered -> Inspected -> Accepted -> Completed -> Archived.

## Invoice and closure

BRD process step 20 requires invoice generation/submission and step 21 links closure to payment received. Full accounting remains out of scope.

Before implementation approve:

- Whether TMS creates the legal invoice or records one created elsewhere.
- Numbering, tax/currency/rounding, lines/source quantities, approval, PDF/template, submission acknowledgement.
- Payment evidence/status required for closure without implementing receivables accounting.
- Partial invoice/payment and credit-note behavior.

Minimum closure should verify approved obligations: outcome, POs, delivery/inspection/POD, required invoice/payment evidence, open exceptions, documents and final reason/date/actor.

## Reconciliation invariants

- Ordered, scheduled, shipped, delivered, accepted and invoiced quantities/amounts must be traceable and cannot exceed approved source amounts without controlled changes.
- All changes after approval are separate version/change records.
- Closing a tender never destroys source, proposal, approval, PO, shipment, invoice or document history.

## Acceptance

- Not-awarded and awarded branches cannot coexist.
- Post-award creation is blocked for a non-awarded/unsubmitted tender.
- Partial delivery/outstanding quantity calculations are concurrency-safe.
- Shipment milestone order, inspection and POD requirements are enforced.
- Closure identifies and blocks unmet mandatory obligations.
