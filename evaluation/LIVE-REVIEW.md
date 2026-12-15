# Live review and buyer timing protocol

## Architecture

The buyer opens an allowlisted bundle. The verifier computes the award or hold and returns the ranked source passages independently of any model call. A model request is optional and starts after the decision is visible. It receives immutable candidate passages for that snapshot and returns only a registered citation or an abstention. The worker has no decision-write interface.

The snapshot ID binds source hashes, bundle configuration, model, and relevant code. The service has a bounded pending queue, coalesces duplicate jobs, and evicts expired results. The client checks its active case and snapshot before displaying a late completion. A timeout, queue saturation or invalid citation leaves the deterministic decision and ranking available. The service is a single-instance, loopback demo with process-local state.

## What was measured

- A browser reached the verifier decision, started a real local Qwen request, and still showed the same decision while the request was pending and after the cited passage arrived.
- A blocked-provider test sent 12 concurrent requests for one snapshot and observed one inference call. Another RFQ's decision remained available. A second distinct hint hit the capacity limit. Additional tests covered an invalid citation, wrong snapshot, explicit abstention, and a provider timeout.
- The eight-case browser walkthrough verified assignment balance, submission, skips, timing schema, and download. These checks establish that the study works. **Zero human buyer sessions have been collected.**
- The original eight-bundle regression remains reproducible. The feasibility comparison records model compute and evidence inspections. It should not be presented as buyer time saved.

## Human study

Start `python server.py` and open `/study.html`. Each participant sees each synthetic case once, four with deterministic ordering and four with the model's recorded suggestion promoted. Two random cohorts switch the assignment and vary case order. The interface hides the mode during the tasks. It stores elapsed wall time and visible-tab time, correctness, selections, and skips in the browser until the participant downloads the JSON. Prepared suggestions isolate review interaction from inference latency. This is an exercise on fixture documents and volunteers can opt out.

Run `python summarize_review_study.py export1.json export2.json` with explicitly supplied human exports. It validates the cohort assignment, checks for repeated sessions, and scores against the reference citations again. Report accuracy and skipped cases with median visible time for correct answers. Compare latency separately when inference must be awaited. With a small or imbalanced sample, treat results as descriptive. The synthetic task measures finding evidence under controlled conditions. Production validity needs permissioned RFQs and working buyers.

## Independent PDF layout check

The external [Untax CNC quote sample](https://untax.io/api/v1/documents/precision-cnc-machining-manufacturing-rfq-quote-first-article-inspection/sample.pdf) is an independently published fillable **template**. The full PDF has 59 extracted lines across the BOM, engineering notes, and signature section. The verifier reconciled $1,600 setup, $12,050 machining, $1,200 finish, and $0 quality costs to $14,850 for 250 parts. It read Rev D from the actual machined-part row. Local Qwen cited an earlier row that independently gives the same part and revision. The test retains the source URL, content hash and verified values. The original PDF is not bundled.

There were no verified full production quotes or buyer-owned email threads available. The separate [public CNC quote record comparison](PUBLIC-QUOTES.md) uses historical buyer-published records. The new template check improves layout independence, with the original issue of production testing open.

[Recorded template check](../model-results/external-cnc-template.json)
