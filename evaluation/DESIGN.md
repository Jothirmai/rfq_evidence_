# Decision memo

## What must work

A buyer wants to award a specific revision at a defensible landed cost before a deadline. A fluent summary has no value if it changes the basis of the purchase. The relevant failures are accepting an obsolete drawing, treating a conditional charge as free, reading quote validity as delivery, and allowing a later email to quietly overwrite the wrong quote.

The workflow distinguishes three things:

1. **Source evidence.** The original text line, document, page and, for a revision, the message header and history.
2. **Suggested interpretation.** A local language model proposes line numbers from candidate lines. It cannot calculate a price, choose a supplier, or dispatch an order.
3. **Decision.** Independent checks establish a supported value, compare revision and commercial terms, and use Decimal to rank eligible suppliers. Unresolved or conflicting evidence cannot become a recommendation in model-review mode. Buyer approval is explicit.

## Why this design

- **Rules alone are the baseline.** They are fast and explainable on known formats. The model is an experiment in candidate selection before supported evidence is verified. On the current recognizable formats it has not proved an advantage over rules alone. Keeping the baseline visible prevents a language-model dependency from being mistaken for a product improvement.
- **Whole-document extraction had too much freedom.** The first runs found source text but confused labels and numbers. Reducing the task to choosing candidates cuts inference context and makes an incorrect citation reviewable. The trade-off is recall. Names and amounts outside supported label patterns are held for review.
- **Pricing is exact; eligibility is separate.** A calculable price can still be ineligible. A quote for the wrong revision or a late delivery stays visible, but is excluded from the ranking.
- **Revision history belongs in the decision.** EML input must match the quote identifier, supplier, and listed sender domain. Changes are applied in timestamp order and conflicts at the same timestamp block the decision. This is matching, not email authentication.
- **A conservative gate is not a product metric by itself.** A system that holds everything is safe on paper and useless at work. Track false clears, false holds, admitted coverage, review time, and discrepancy reasons. Shadow the buyer on anonymized real CNC RFQs before deciding whether the model earns its latency.

## Review threshold

The review sample is closer to a reliable prototype than the first demo. It still falls short of production ownership because it lacks real CNC document coverage, buyer calibration, authentication for email, and any state beyond the demo session. Never use the supplied prototype to authorize a purchase.
