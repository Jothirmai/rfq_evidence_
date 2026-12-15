"""Compare the shipped baseline, local model and same-verifier ablation on new quote variants."""
from pathlib import Path
from tempfile import TemporaryDirectory
from time import monotonic
from reportlab.pdfgen import canvas
from buyer_case import assisted_package, encode
from engine import compare_package

ROOT = Path(__file__).parent
DOCS = ROOT / "documents"
ENDPOINT = "http://127.0.0.1:8011/v1"
MODEL = "qwen2.5-1.5b-q4"
CASES = [
    ("firm terms in prose", ["We will deliver within 8 calendar days after your purchase order.",
      "Freight to your site is INR 1,450."], [], "FW-502"),
    ("confirmed zero freight", ["Delivery is guaranteed within 11 calendar days of PO.",
      "Our firm freight charge is INR 0 to your site."], [], "FW-502"),
    ("mixed old and current deadlines", ["We will deliver within 8 calendar days of PO.",
      "We will deliver within 16 calendar days of PO.", "Freight to your site is INR 850."], [], "VP-101"),
    ("collection excludes delivery freight", ["We will dispatch within 9 calendar days after PO.",
      "Freight excluded if delivery is required."], [], "VP-101"),
    ("dispatch is not arrival", ["We will dispatch within 4 calendar days after PO.",
      "Freight to your site is INR 950."], [], "VP-101"),
    ("business day promise", ["We will deliver within 11 business days from PO.",
      "Freight to your site is INR 1,250."], [], "VP-101"),
    ("firm terms superseded by revision email", ["We will deliver within 9 calendar days of PO.",
      "Freight to your site is INR 1,500."], [DOCS/"revision.eml"], "VP-101"),
]
BASE = [
    "Supplier: ForgeWorks", "Offer number: FW-502", "Print: MB-247 Rev C",
    "Alloy: 6061-T6", "Surface treatment: Clear anodize", "Batch size: 120",
    "Currency: INR", "Rate per part: INR 482", "Tooling: INR 1,900",
    "MTC: Included", "Revision sender: forgeworks.example",
]


def quote(path, terms):
    doc = canvas.Canvas(str(path), invariant=1)
    for offset, line in enumerate(BASE+terms):
        draw_x = 62 if offset < len(BASE) else 40
        doc.drawString(draw_x, 780 - 23*offset, line)
    doc.save()


def run():
    with TemporaryDirectory() as tmp:
        for index, (name, terms, emails, expected) in enumerate(CASES, 1):
            path = Path(tmp) / f"unseen-commercial-{index}.pdf"
            quote(path, terms)
            args = DOCS/"drawing-C.pdf", DOCS/"rfq.txt", [path, DOCS/"vector.pdf"], emails
            start = monotonic()
            baseline = compare_package(*args)
            baseline_seconds = monotonic() - start
            start = monotonic()
            tested = assisted_package(*args, ENDPOINT, MODEL)
            model_seconds = monotonic() - start
            start = monotonic()
            ablation = assisted_package(*args, ENDPOINT, MODEL, exhaustive=True)
            ablation_seconds = monotonic() - start
            yield {"case":name,"expected":expected,"baseline":baseline["winner"],"model":tested["winner"],
                   "verifier_only":ablation["winner"],
                   "forge_eligible": {
                       "expected": expected == "FW-502",
                       "baseline": not baseline["quotes"][0]["flags"],
                       "model": not tested["quotes"][0]["flags"],
                       "verifier_only": not ablation["quotes"][0]["flags"],
                   },
                   "seconds":{key:round(value,3) for key,value in {
                     "baseline":baseline_seconds,"model":model_seconds,"verifier_only":ablation_seconds}.items()},
                   "evidence":tested["quotes"][0]["recovery"],"revision":tested["changes"]}


if __name__ == "__main__":
    results = []
    for row in run():
        results.append(row)
        (ROOT/"model-results"/"buyer-case.json").write_text(encode(results)+"\n")
        print(row["case"],row["expected"],row["baseline"],row["model"],row["verifier_only"],flush=True)
