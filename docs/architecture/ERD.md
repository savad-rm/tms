# Logical Entity Model

This is the implementation map, not a final physical schema. Fields for unresolved policy areas remain gated.

```mermaid
erDiagram
  USER }o--o{ ROLE : assigned
  ROLE }o--o{ PERMISSION : grants
  CUSTOMER ||--o{ TENDER : issues
  TENDER ||--|{ TENDER_ITEM : contains
  PRODUCT ||--o{ TENDER_ITEM : references
  TENDER ||--o{ TENDER_TEAM : staffed_by
  USER ||--o{ TENDER_TEAM : member
  TENDER ||--o{ RFQ : sources
  RFQ ||--|{ RFQ_ITEM : contains
  SUPPLIER }o--o{ RFQ : invited
  RFQ ||--o{ QUOTATION : receives
  QUOTATION ||--|{ QUOTATION_LINE : prices
  TENDER ||--o{ COMMERCIAL_PROPOSAL : versions
  TENDER ||--o{ TECHNICAL_PROPOSAL : versions
  TECHNICAL_PROPOSAL ||--|{ COMPLIANCE_ITEM : assesses
  TENDER ||--o{ SAMPLE_REQUEST : requires
  SAMPLE_REQUEST ||--o{ SAMPLE_EVENT : history
  TENDER ||--o{ SUBMISSION : submitted_as
  TENDER ||--o{ APPROVAL_INSTANCE : governed_by
  APPROVAL_INSTANCE ||--|{ APPROVAL_STEP : routes
  TENDER ||--o{ PURCHASE_ORDER : awarded_into
  PURCHASE_ORDER ||--|{ PURCHASE_ORDER_LINE : contains
  PURCHASE_ORDER ||--o{ SHIPMENT : fulfilled_by
  SHIPMENT ||--o{ SHIPMENT_MILESTONE : tracks
  TENDER ||--o{ INVOICE_RECORD : closes_with
  DOCUMENT ||--|{ DOCUMENT_VERSION : versions
  USER ||--o{ AUDIT_EVENT : performs
```

## Common record rules

Mutable business roots carry UUID, human code where needed, created/updated timestamps and actors, status, and archival metadata. Histories and audit events are append-only. Documents use explicit link tables to business entities where referential integrity matters. Money stores amount plus ISO currency; conversion policy is unresolved.

