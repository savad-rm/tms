# ADR-0002: Controlled-content policy boundaries

**Status:** Accepted as an implementation boundary; organization values remain pending.

Document upload is limited by `TMS_MAX_DOCUMENT_BYTES`. Production defaults to `TMS_REQUIRE_MALWARE_SCAN=true`; versions cannot publish or download until an authorized scanner records a clean result. Development may explicitly use `not_required`. This prevents the absent production scanner from becoming an implicit bypass.

Commercial proposal arithmetic uses explicit per-unit supplier cost, freight, customs, tax, other cost, markup percentage, and discount values. Internal values retain four decimal places with `ROUND_HALF_UP`; selling unit price is `(landed unit cost × (1 + markup/100)) − unit discount`, floored at zero. Cross-currency conversion is not performed. This deterministic baseline does not settle organization-specific tax, currency conversion, approval thresholds, or customer-document rounding; those remain configuration decisions before production proposal output is approved.

Generation jobs intentionally remain in a visible `awaiting_renderer` state until branding, templates, and output policy are approved. The system does not label a placeholder as a generated customer PDF.
