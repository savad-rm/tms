# Source Register

This project is a greenfield Tender Management System. The other repositories in the parent workspace are unrelated and must not influence its architecture, UI, dependencies, naming, or product behavior.

## Primary sources

### Business Requirements Document

`Business Requirements Document (BRD).pdf`, version 1.0, prepared by IMC Business Solutions, is the highest product authority currently available.

It defines:

- A centralized web application for medical-equipment and pharmaceutical trading companies.
- Replacement of Excel-based tender operations.
- Tender, RFQ, proposal, sample, label/sticker, document, approval, submission, purchase order, shipment, reporting, invoicing, and closure activity.
- Roles for Sales, Technical, Procurement, Finance, Warehouse, and Management.
- A 21-step process diagram with awarded and not-awarded branches.

### Legacy master document

`MASTER_AI_INSTRUCTIONS.md` is a generated compilation. Its early requirements and architecture sections expand the BRD usefully, but later sections contradict them.

Use these embedded sections as supporting sources:

- `PROJECT_VISION`
- `BUSINESS_REQUIREMENTS`
- `FUNCTIONAL_REQUIREMENTS` (FR-001 through FR-100)
- `NON_FUNCTIONAL_REQUIREMENTS` (NFR-001 through NFR-050)
- `USE_CASE_SPECIFICATION`, `USER_STORIES`, and `ACCEPTANCE_CRITERIA`
- `SYSTEM_ARCHITECTURE`, `DOMAIN_DRIVEN_ARCHITECTURE`, `API_ARCHITECTURE`, `SECURITY_ARCHITECTURE`
- `DATABASE_ARCHITECTURE`, `ENTITY_RELATIONSHIP_MODEL`, `DATA_DICTIONARY`
- `UI_UX_PRINCIPLES`, `DESIGN_SYSTEM`, `SCREEN_LAYOUT_STANDARDS`, `USER_EXPERIENCE_PATTERNS`
- Module specifications, subject to the gaps recorded in `LEGACY_AUDIT.md`

Do not use the later generic infrastructure, coding-standard, project-structure, SaaS, or quick-reference sections when they contradict the approved baseline.

## Decision policy

- Requirements must be traceable to a source ID or an explicit user decision.
- An architectural choice may clarify implementation but may not remove a BRD capability.
- A module specification may add detail but may not contradict the BRD or early formal requirements.
- Missing detail is an open decision, not permission to invent behavior.
- Update the conflict/gap register whenever a user resolves an open decision.

## Terminology

- Customer: organization issuing/evaluating the tender and receiving the final submission.
- Supplier: organization/manufacturer providing quotations or products.
- Tender: the root business opportunity and lifecycle record.
- RFQ: request sent to suppliers for price, terms, and lead-time information.
- Commercial proposal: customer-facing price and commercial terms.
- Technical proposal: customer-facing compliance, specifications, certificates, catalogues, and technical documentation.
- Award: customer acceptance of the tender.
- Not awarded: customer rejection/loss outcome; reason must be recorded before closure.
- Purchase order: post-award order record. The exact customer-PO versus supplier-PO model is unresolved.
- Shipment: fulfillment movement and delivery tracking.
- Project closure: completion after delivery and invoice/payment handling, or closure after a not-awarded decision.

