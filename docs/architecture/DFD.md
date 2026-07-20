# Data-Flow Diagrams

## Context diagram

```mermaid
flowchart LR
  C["Customer / tender issuer"] -->|Tender documents, evaluation, award| T["Tender Management System"]
  S["Suppliers / manufacturers"] -->|Quotations, terms, documents| T
  U["Internal departments"] <-->|Operational records, decisions, queues| T
  M["Management"] <-->|Approvals, dashboards, reports| T
  T -->|RFQs and communications| S
  T -->|Proposal package, samples, fulfillment evidence| C
  T -->|Notifications| E["Email service"]
```

## Level 1

```mermaid
flowchart TB
  U["Authorized users"] --> P1["1. Identity and administration"]
  U --> P2["2. Maintain master data"]
  U --> P3["3. Register and manage tender"]
  U --> P4["4. Source and compare"]
  U --> P5["5. Prepare proposals, samples and labels"]
  U --> P6["6. Approve and submit"]
  U --> P7["7. Fulfill and close"]
  U --> P8["8. Monitor and report"]
  P1 <--> D1[(Identity / configuration)]
  P2 <--> D2[(Customers / products / suppliers)]
  P3 <--> D3[(Tenders / items / timeline)]
  P4 <--> D4[(RFQs / quotation revisions)]
  P5 <--> D5[(Proposals / samples / labels)]
  P6 <--> D6[(Approvals / submissions)]
  P7 <--> D7[(Orders / shipments / closure)]
  P8 --> D1
  P8 --> D2
  P8 --> D3
  P8 --> D4
  P8 --> D5
  P8 --> D6
  P8 --> D7
  P1 --> A[(Immutable audit)]
  P2 --> A
  P3 --> A
  P4 --> A
  P5 --> A
  P6 --> A
  P7 --> A
  P8 --> A
  P3 <--> X[(Controlled documents)]
  P5 <--> X
  P6 <--> X
  P7 <--> X
```

## Tender-to-submission detail

```mermaid
flowchart LR
  I["Tender intake"] --> Q["Scope and item review"] --> R["RFQ issue"] --> V["Quotation revisions/comparison"] --> CP["Commercial proposal"]
  V --> TP["Technical proposal"]
  CP --> A["Configured approval"]
  TP --> A
  A -->|Approved locked package| S["Submission record"] --> E["Client evaluation"]
  E -->|Not awarded + reason| C["Close"]
  E -->|Awarded| F["Order / shipment / invoice evidence"] --> C
```

