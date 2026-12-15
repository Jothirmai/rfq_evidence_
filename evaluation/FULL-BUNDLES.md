# Testing complete RFQ document bundles

## What ran

Eight synthetic packages. Each includes three three-page supplier quotation PDFs, two dimensioned drawing revisions and an RFQ. Four include complete multipart EML replies, with a controlled sender roster, quoted history and timestamps. The process reads all text pages and authored mail, keeps quoted history as separate evidence, and records the input file hashes. The older and released drawings carry different bore callouts. The explicit buyer-provided release drives eligibility, even when the older quote is cheaper.

These are repeatable, independently inspectable fixtures, including a stale drawing, a real revision of the synthetic terms, a conflicting revision, an unapproved sender, a finish substitution and uncertain freight. Inputs are synthetic. Full production supplier PDFs or buyer-owned threads were not available. The separate public-quote suite remains quote-record retrieval evaluation.

## Gates and measurement

The existing strongest deterministic comparator includes exhaustive verification of supported prose commitments. We add a bundle-level release gate, parse current content separately from quoted history, match quote identity against a buyer-provided exact sender roster, and hold conflicting same-time revisions. Claimed sender equality is not mail authentication. Purchase decisions and cited supporting inputs are identical with or without the model.

The non-model buyer-review ranker uses lexical hits, adjacent context, domain synonyms, number words, document type and release/recency information. Local Qwen 2.5 1.5B re-ranks citations from its first 22 candidates and may abstain. A selected span is shown first and the original list is used if it fails. The reference filename and exact passage are labeled separately from the model input. The earlier lexical dry run motivated a stronger ranker before this recorded comparison, so this is an exploratory fixture regression, not blind external validation.

The review proxy counts passages checked through the first exact reference citation. Incorrect model suggestions count as work. If the reference is absent from the candidate shortlist, the original sequence remains available. Each case is measured on the same complete bundle.

| Measure | Deterministic | Qwen first, then deterministic |
| --- | ---: | ---: |
| Correct award or hold | 8/8 | 8/8 |
| Passages to labeled evidence | 67 | 64 |
| Median local compute time | 0.204 s | 7.623 s |

- Released drawing bore: **2 → 1** passages.
- Freight billed at actuals: **4 → 1** passages.
- Same-time revision conflict: **1 → 2** passages. The model surfaced pricing validity instead of the relevant email.
- Five cases tied.

An exploratory second run with local Qwen 2.5 3B used the same candidate shortlist and fixtures. It reached the evidence in 62 passages, five fewer than deterministic ranking, with a median of 16.68 seconds per package. It introduced no extra passage on this set. Both models retain the same 8/8 verifier decisions. Runs were conducted in the shared environment and are not apples-to-apples throughput benchmarks. [3B traces](../model-results/full-bundles-3b.json)

Across these recorded runs model-first added about 68 seconds of compute for three fewer inspections. If every inference blocks the buyer, the aggregate break-even exceeds 22 seconds per avoided inspection. On the successful freight case alone, about 11 seconds of additional compute traded for three avoided inspections. That is a threshold calculation, not a measured buyer time saving. Timings vary in a concurrent environment.

## Release recommendation

Keep the verifier and deterministic ranking as the default route. Model retrieval is an explainable optional aid. Before deploying, measure time-to-evidence, false holds and false clears with buyers on permissioned live RFQs, and use authenticated email and explicit document-release controls. This prototype does not offer OCR, buyer-side authentication, purchase-order writes, or automatic awards.

Run `python make_bundle_fixtures.py` for the complete synthetic file set, `python evaluate_full_bundles.py` for inference, and `python validate_full_bundles.py` for offline decision and provenance checks on the committed artifacts. Generated mail MIME boundaries may change on regeneration, so regenerate recorded results before validating hashes. The test dependencies are Python, Poppler and ReportLab. See the [recorded comparison](../model-results/full-bundles.json).
