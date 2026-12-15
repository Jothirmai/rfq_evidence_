# Public CNC quote evidence

## Sources

- Otron Atlas reports five prices captured from CNC platform quote flows for the same single-unit aluminum bracket on March 1, 2026. The benchmark also reports unpriced attempts. The attached “Evidence link” entries lead to general platform pages. The public material used here is the buyer's benchmark table and short excerpts from its write-up. It contains no original downloadable supplier PDF. [Benchmark](https://www.otronatlas.com/price-comparison/) · [Commercial scope](https://www.otronatlas.com/price-comparison/is-xometry-expensive/) · [Methodology](https://www.otronatlas.com/price-comparison/methodology/)
- The Unified repository publishes Protolabs review-page captures by part and quantity. The evaluation transcribes selected source rows from this JSON. No upload or fresh request to the vendor was made for this test. [Captured rows](https://github.com/unifiedeng/unified/blob/3569ad7bd82ae57b28c8cdf80059519658352628/testparts/quotes/review_results.json) · [Collection notes](https://github.com/unifiedeng/unified/blob/main/testparts/quotes/VALIDATION.md)

## Method

Each case supplies a question and a small set of candidate source lines. An answer is correct if it selects the manually labeled evidence tag or abstains where no supported term exists. These are nine field-level checks from two source families, not nine independent quotes. This tests relative performance on prepared evidence, not whole-document extraction. Amounts are historical and kept in the reported currency.

- Strict rules require conservative labeled fields, similar to the existing verifier's scope.
- A stronger format-aware verifier adds common text patterns visible in these records. This is an exploratory in-sample control. It has not been tested on unseen source families.
- Qwen 2.5 1.5B selects a citation or abstains. It does not invent prices or authorize awards. The guard requires direct evidence for a confirmed delivered amount or duration and withholds unsupported citations. Surviving citations remain buyer-review suggestions.

## Results

| Approach | Correct |
| --- | ---: |
| Strict verifier | 5/9 |
| Raw local Qwen | 5/9 |
| Local Qwen with evidence guard | 8/9 |
| Format-aware verifier | 9/9 |

The model recovered Hubs' original EUR 141.66 quote, Xometry's shipping/customs inclusion statement, and SendCutSend's calendar arrival date when the strict rules abstained. The format-aware rules recovered all three as well. The model missed the explicit tax exclusion for Xometry.

The raw model also picked an estimated RapidDirect delivered price, an estimated RapidDirect arrival, and Jiga's quote turnaround. The guard held all three. A confirmed supplier delivery term remains unavailable on those lines. There is no observed model advantage over the stronger verifier on this sample. Keep deterministic verification as the buyer-facing default and use model citations as review aids.

The annotated inputs and raw model choices are committed so a reviewer can reproduce or dispute a label. Rerun with `python evaluate_public_quotes.py` and the local llama.cpp endpoint. The fixture checksum is included in the report. Manually fixed snippets and small exploratory controls do not establish accuracy on production purchasing documents.

[Cases](public_quotes.json) · [Recorded results](../model-results/public-quotes.json)
