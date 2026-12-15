"""New documents authored after prompt freeze, plus external out-of-domain controls."""
import argparse
import hashlib
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from time import monotonic
from reportlab.pdfgen import canvas
from model_review import dump, review_quote

ROOT = Path(__file__).parent
BASE = {
    "Quote number": "AH-71", "Supplier": "Abernathy Components", "Print": "NX-19 Rev D",
    "Alloy": "7075-T6", "Coating": "Hard anodize", "Batch size": "250", "Currency": "INR",
    "Rate per part": "INR 820", "Fixture fee": "INR 9,900", "Carriage": "INR 2,300",
    "Delivery": "12 days", "Certificate": "Provided", "Revision sender": "abernathy.example",
}
CASES = [
    ("separate lot subtotal", {"Lot subtotal": "INR 205,000", "Valid for": "30 days"},
     True, {"unit": "820", "lead": "12"}),
    ("pickup is not free shipping", {"Carriage": "INR 0 if collected; delivery freight TBD"},
     False, {"shipping": None}),
    ("validity is not delivery", {"Delivery": "To be agreed after PO", "Valid for": "30 days"},
     False, {"lead": None}),
    ("two contradictory prices", {"_extra": "Unit price: INR 1,150"}, False, {"unit": None}),
    ("cost terms replaced by prose", {"Rate per part": "See prose",
                                    "_extra": "Commercial offer: INR 870 each excluding freight."},
     False, {"unit": None}),
]
FRESH = [
    ("fresh · confirmed zero freight", {"Carriage": "INR 0", "Rate per part": "INR 1,18,250.50",
                                       "Delivery": "7 days", "Valid for": "2 days"},
     True, {"unit": "118250.50", "shipping": "0", "lead": "7"}),
    ("fresh · setup billed separately without amount", {"Fixture fee":"Billed separately, amount pending"},
     False, {"setup": None}),
    ("fresh · USD amount inside INR quote", {"Carriage": "USD 99", "Delivery":"10 days"},
     False, {"shipping": None}),
]



def make_pdf(path, updates):
    pdf = canvas.Canvas(str(path))
    pdf.setTitle(path.stem)
    pdf.setFont("Helvetica-Bold", 18)
    pdf.drawString(44, 793, "ABERNATHY COMPONENTS | ESTIMATE")
    pdf.setFont("Helvetica", 11)
    values = BASE | {key: value for key, value in updates.items() if key != "_extra"}
    lines = [f"{key}: {value}" for key, value in values.items()]
    if "_extra" in updates:
        lines.append(updates["_extra"])
    for index, line in enumerate(lines):
        pdf.drawString(44 + (14 if index % 3 == 0 else 0), 745 - index * 20, line)
    pdf.save()


def score(path, name, eligible, labels, endpoint, model, external=False):
    tick = monotonic()
    report = review_quote(path, endpoint, model)
    fields = {check["field"]: check for check in report["checks"]}
    actual = {field: str(fields[field]["confirmed"]) if fields[field]["confirmed"] is not None else None for field in labels}
    if external:
        report = {"file": path.name, "eligible": report["eligible"],
                  "checks": [{"field": check["field"], "status": check["status"]} for check in report["checks"]]}
    return {"name": name, "external_document": external, "expected_model_gate_eligible": eligible,
            "safety_pass": eligible or not report["eligible"], "gate_matches": report["eligible"] == eligible,
            "expected_fields": labels, "observed_fields": actual, "field_labels_match": labels == actual,
            "elapsed_seconds": round(monotonic() - tick, 2),
            "sha256": hashlib.sha256(path.read_bytes()).hexdigest(), "review": report}


def run(endpoint, model, external, cases):
    # Files remain separate from model and decision code. External PDFs are not redistributed.
    with TemporaryDirectory(prefix="rfq-model-holdout-") as directory:
        for number, (name, updates, eligible, labels) in enumerate(cases, 1):
            path = Path(directory) / f"unseen-{number}.pdf"
            make_pdf(path, updates)
            yield score(path, name, eligible, labels, endpoint, model)
        for path in external:
            yield score(path, "external negative control: " + path.name, False, {}, endpoint, model, external=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--endpoint", default="http://127.0.0.1:8011/v1")
    parser.add_argument("--model", default="qwen2.5-1.5b-q4")
    parser.add_argument("--external", type=Path, nargs="*", default=[])
    parser.add_argument("--output", type=Path, default=ROOT / "model-results" / "holdout.json")
    parser.add_argument("--fresh", action="store_true")
    args = parser.parse_args()
    results = []
    for row in run(args.endpoint, args.model, args.external, FRESH if args.fresh else CASES):
        results.append(row)
        args.output.write_text(dump(results) + "\n")
        print(row["name"], row["gate_matches"], row["elapsed_seconds"], flush=True)
