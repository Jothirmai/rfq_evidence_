# When the stricter parser leaves money on the table

**Decision:** Use the expanded evidence verifier for the buyer recommendation. Keep the local model as a comparison mode. The model recovered valid terms the old parser missed, but the verifier recovered the same terms unaided. Nothing in this test justifies paying a latency penalty or making the model an availability dependency.

## Workflow

ForgeWorks includes its freight and delivery promises in prose instead of the original quote fields. The strict parser holds the quote and selects Vector at ₹63,000. The expanded verifier reads two explicit commitments, recomputes landed cost and recommends ForgeWorks at ₹61,900. These are sample prices, not savings measured on an actual purchase. Applying the supplier revision moves ForgeWorks to 18 days against a 12-day requirement, returning the recommendation to Vector. The buyer can download the calculation and source lines.

The fallback is limited to delivery from the purchase order in calendar days and firm destination freight in the quote currency. A dispatch promise does not establish buyer arrival. Unsupported commercial conditions, mixed units and conflicting commitments lead to review. The verifier checks all supported candidate values for conflicts even when the model selects one line.

## Experiment

The separate seven-case fixture file contains two safely recoverable prose cases and five cases in which the alternative supplier should still win. Both the local-model path and the same-verifier ablation returned seven expected recommendations. The shipped strict parser returned five. The first numerical selector returned prices or durations where line IDs were expected, holding otherwise valid quotes. Constraining the second selector to opaque evidence tags fixed those misses on the same cases. This is a regression result after a prompt change and provides no estimate of out-of-sample accuracy.

In this single local run the median was 1.97 seconds for model-assisted analysis and 0.063 seconds for the verifier alone. These are descriptive timings on one machine, not a production latency benchmark.

Before enabling a model in the buyer path, compare against this stronger verifier on an independently labeled sample of real CNC RFQs. Measure decisions that would falsely clear a supplier, eligible quotes held, and operator review time. A model must improve the latter two without making the first worse.

[Seven-case results](../model-results/buyer-case.json) · [First selector run](../model-results/buyer-case-numbered.json)
