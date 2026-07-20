# Requirements Traceability Matrix

| Requirement range | Source | Architecture/module | Primary verification |
|---|---|---|---|
| FR-001–004 | BRD roles; legacy FR-001–018 | Identity, Administration, Dashboard | Auth/RBAC integration and security tests |
| FR-010–012 | BRD masters; legacy FR-026–037 | Customer, Product, Supplier | CRUD, version, permission, archive tests |
| FR-020–023 | BRD steps 1–5, 15–17, 21 | Tender | State-machine, deadline, item, submission/outcome tests |
| FR-030–032 | BRD steps 6–8 | RFQ/Quotation | Issue guard, revision and comparison tests |
| FR-040–041 | BRD steps 9–11 | Proposal modules | Calculation, version/lock, document tests |
| FR-050 | BRD document control | Documents | Version, access, integrity, download-audit tests |
| FR-060 | BRD step 14 | Approvals | Route, decision, delegation, SLA tests |
| FR-070–071 | BRD steps 12–13 | Samples/Labels | Lifecycle, template and print-history tests |
| FR-080–082 | BRD steps 18–21 | Orders, Shipments, Closure | Award guard, partial delivery, closure tests |
| FR-090–093 | BRD reports/admin | Notifications, Reporting, Audit, Admin | Delivery, export, audit immutability and config tests |
| NFR-001–010 | BRD NFR; reviewed baseline | Platform/operations/UI | Load, accessibility, security, restore and deployment evidence |

Detailed test-case IDs are added with each implemented slice. No row is marked verified merely because code exists.

