# RFQ Evidence Lab

Maintained by [Karri Jothirmai](https://github.com/Jothirmai).

A buyer-facing prototype for comparing CNC supplier quotes against a released drawing, RFQ requirements, and later supplier revisions. It recommends an eligible supplier and leaves the purchase decision to a human.

**[Watch the 90-second walkthrough](demo/rfq-walkthrough.mp4)** · [Design decisions](evaluation/DESIGN.md) · [Evaluation protocol](evaluation/PROTOCOL.md)


## Live review and timing exercise

Open `/live-review.html` to review a verifier decision and optionally queue a source suggestion while it stays usable. `/study.html` runs a counterbalanced timing exercise with local export. The instrument has been tested in the browser. No buyer timings have been collected. An independently published CNC PDF template adds a full-document layout check. [Architecture, measurements and limitations](evaluation/LIVE-REVIEW.md)

## Complete RFQ bundle evaluation

Open `/full-bundles.html` to review eight complete synthetic RFQs, including three-page quotes, buyer-declared engineering releases and multipart email threads. Both approaches reached all eight expected awards or holds. The model moved the reference evidence higher on two cases and added a wrong first suggestion on one. Aggregate review effort moved from 67 to 64 passages, while median compute rose from about 0.2 to 7.6 seconds. No buyers were timed. [Full method and results](evaluation/FULL-BUNDLES.md)

## Public CNC quote benchmark

Open `/public-quotes.html` to inspect results on buyer-published CNC platform prices and Protolabs quote captures. The local model plus guard retrieved 8/9 labeled citations compared with 5/9 for the strict verifier and 9/9 for format-aware rules. The model found useful evidence beyond the strict schema, while the stronger deterministic control won on this exploratory sample. [Methods and sources](evaluation/PUBLIC-QUOTES.md)

## Start here

After running the server, open `/buyer.html` for the commercial terms case. The original strict parser recommends Vector at ₹63,000 because it misses ForgeWorks’ freight and delivery promises in prose. Source verification recovers those commitments and recommends ForgeWorks at ₹61,900. A later email pushes ForgeWorks past the deadline and switches the recommendation back. Download the decision evidence directly from the review screen.

The local model and the same verifier with the model removed both matched **7/7** expected recommendations in the synthetic comparison. The strict parser matched **5/7**. The buyer case defaults to the verifier because there was no measured model advantage. [Decision memo](evaluation/BUYER-DECISION.md) · [Raw comparison](model-results/buyer-case.json)

## Original drawing and revision case

Three suppliers quote drawing MB-247. Atlas is cheapest but priced Rev B, while the RFQ requires Rev C. ForgeWorks initially leads. An EML updates its delivery from 10 to 18 days, exceeding the 12-day deadline. Vector becomes the lowest eligible quote. The UI keeps the original quote, revised terms, and source evidence visible.

A recorded Qwen run also selected “Delivery: To be agreed after PO” from a held-out document. The evidence gate refuses it because it contains no committed number of days. In the same trace, the model can retrieve a real document line and still fail to establish the answer.

## Run

Requirements are Python 3.11+ and Poppler (`pdftotext`). Open the UI at port 3003 in the same environment.

```sh
python server.py
```

The deterministic comparison and recorded inference work without model weights. For live inference, use a local llama.cpp server with an OpenAI-compatible structured-output endpoint. No API key is needed. Download the [Qwen 2.5 1.5B Instruct Q4_K_M weights](https://huggingface.co/Qwen/Qwen2.5-1.5B-Instruct-GGUF). The tested GGUF SHA-256 is `6a1a2eb6d15622bf3c96857206351ba97e1af16c30d7a74ee38970e434e9407e`.

```sh
llama-server -m /path/to/qwen2.5-1.5b-instruct-q4_k_m.gguf \
  --alias qwen2.5-1.5b-q4 --host 127.0.0.1 --port 8011 -c 4096 -t 5 --parallel 1 --jinja
```

Click **Run local model** or require model evidence review on a PDF/EML upload. `RFQ_MODEL_ENDPOINT` and `RFQ_MODEL_NAME` can override the local defaults.

## Results

| Evaluation | Outcome |
| --- | --- |
| Original full-document extraction | 0 of 3 ordinary model evidence reviews passed. Incorrect citations caused false holds. |
| Candidate-line model review | 3 of 3 on the original three quotes. Business rules still hold ineligible suppliers. |
| Frozen-case regression rerun | 8 of 8 expected gate decisions, including three external negative controls. |
| Fresh synthetic cases, after freezing final selector | 3 of 3 expected gate decisions. |
| Deterministic comparator | 12 of 12 previous regression cases after fixing Indian number grouping. |

The independently authored supplier sample is a public fictional industrial-flooring quote, **not a production CNC quote**. Holding it tests rejection of an unrelated supplier document. Results do not estimate extraction accuracy on real supplier traffic. The model remains limited to recognizable fields and may add false holds. Images and scanned PDFs need OCR, incoming EML lacks authenticated sender verification, and approvals are local demo state.

Reproduce the synthetic evaluations with `python holdout_cases.py`, `python evaluate_model.py`, and `python evaluate_model.py --fresh --output model-results/fresh.json`. Install ReportLab for evaluation fixture generation. Model output and evaluation artifacts are in `model-results/`. The model and external documents are not included.
