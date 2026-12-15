# Evaluation protocol

The unit of evaluation is a supplier document, and the unit of the purchasing decision is an RFQ. Mixing these two can hide a model error: a wrong field can coincidentally leave the same winning supplier.

The initial implementation asked the model to return values and line numbers. The first revision asked for line numbers from the entire document. Both blocked all three ordinary demonstration quotes. The final implementation retrieves candidate lines using documented field aliases, asks the model to choose a line or abstain, and independently checks the chosen line. This narrows the task and reduces opportunities to copy the wrong pricing column. It also limits the extraction coverage to recognizable fields.

- Original package: original engineering PDFs, three quote PDFs and a supplier EML. Inspect the original and revised decisions.
- Frozen cases: five new synthetic quote variants created after the initial prompt was frozen. A false-clear is an unsafe result. An eligible quote held for review is a usability failure, so it is counted separately. Once a case has been used for redesign, reruns are regression results.
- External negatives: a separately authored fictional industrial-flooring supplier quotation generated using [Halcyon's public demo source](https://github.com/donzou08/halcyon-quotation-demo/tree/9a1bc728c54a729269838d3325b4be7220957bab), and two independent [invoice2data fixtures](https://github.com/invoice-x/invoice2data/tree/master/tests) used as out-of-domain tests. The external quote is a supplier document with tabular prices; it is deliberately outside the CNC RFQ. The other files are negative controls, not quotes. Original third-party PDFs are not distributed. Recorded results use the source hash and omit external document contents.
- Keep the false-clear and false-hold counts visible. Results on this small set cannot estimate accuracy on real production CNC quote traffic.

Run `python evaluate_model.py`, or pass external PDF paths after `--external` to rerun those controls. Record the model, prompt revision and source hashes. Results from external controls are redacted by the evaluation code.
