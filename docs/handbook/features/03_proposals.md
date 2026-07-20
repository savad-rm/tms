# Feature Blueprint: Commercial and Technical Proposals

## Commercial proposal

### Purpose and requirements

Generate a traceable customer-facing commercial offer from approved quotation sources and configured costs (FR-043-046).

### Rules

- One tender and approved pricing source per line; proposal's RFQ relationship must be explicit.
- Price is derived from supplier quotation, configured cost, or an authorized audited override.
- Calculate supplier cost, freight, customs, tax, other costs, total landed cost, markup/margin, discount, selling price, and totals using an approved rounding/currency policy.
- Manual margin modification is prohibited; discounts/margins beyond configured thresholds require approval.
- Approved/published proposal is locked. Change creates a new version with reason and source lineage.
- Internal cost/margin data is permission-sensitive and never appears in the customer PDF unintentionally.

### UI/data/output

- Proposal list/detail, pricing worksheet, cost breakdown, margin analysis, discount/terms editor, versions/comparison, approval and document/history tabs.
- Store immutable proposal header and line snapshots so later master/quotation changes cannot alter an issued version.
- Generated PDF/BOQ includes customer/tender identity, scope/items, selling prices, currency, validity, delivery/payment terms, exclusions/notes, version and document number.

## Technical proposal

### Purpose and requirements

Generate a traceable technical submission containing product specifications, supporting documents, and a compliance matrix (FR-047-050).

### Rules

- One tender; relationship to the selected commercial/proposed product set must be explicit.
- Every tender requirement/product has compliance status and evidence.
- Non-compliant items require an approved technical-deviation workflow before inclusion.
- Scope of supply, exclusions, assumptions, deviations, calculations, drawings, certificates, catalogues/datasheets and attachments are versioned.
- Approved proposal is locked; changes create a new version with reason.

### Compliance statuses

Use a controlled lookup approved before implementation, minimally covering Compliant, Partially Compliant, Non-Compliant, and Not Applicable. Define scoring treatment explicitly; do not infer percentages.

### UI/data/output

- Proposal list/detail, compliance matrix, engineering documents, drawings/calculations if required, deviations/assumptions, versions, approval and history.
- Store requirement text, response, status, evidence links, deviation, reviewer and version snapshot.
- Generated PDF contains scope, item specifications, matrix, deviations, certificates/catalogues and version metadata.

## Shared proposal workflow

Draft/preparation -> review -> pending approval -> approved -> locked -> submitted -> archived.

- Generation runs asynchronously and reports queued/running/completed/failed.
- Output checksum and manifest connect the generated artifact to exact proposal/document versions.
- Approval rejection requires a comment; resubmission creates traceable revision behavior.
- The final tender package references exactly one approved commercial version and one approved technical version.

## Acceptance

- Totals/margins/discount thresholds and rounding are covered by deterministic tests.
- No proposal can be generated from missing/ineligible source data.
- Older versions and their PDFs remain byte-identifiable and unchanged.
- Technical non-compliance/deviation guards work server-side.
- Final PDFs are visually reviewed and contain no internal-only information.

