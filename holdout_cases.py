"""Freeze expected decisions separately from the engine and the demo documents."""
from pathlib import Path
from tempfile import TemporaryDirectory
import json
from reportlab.pdfgen import canvas
from engine import compare_package

HERE = Path(__file__).parent

def pdf(path, lines):
    out = canvas.Canvas(str(path))
    for i, line in enumerate(lines):
        out.drawString(48, 790 - i * 24, line)
    out.save()


def email(path, from_domain, lead, time="11:00:00", reference="HX-336"):
    path.write_text(
        f"From: updates@{from_domain}\n"
        f"Date: Fri, 11 Dec 2026 {time} +0530\n"
        f"Subject: Updated dispatch\nContent-Type: text/plain; charset=utf-8\n\n"
        f"Quote reference: {reference}\nVendor: Helix Parts\nUpdated delivery: {lead} days\n"
    )


def run():
    cases = [
        ("alternate vendor layout", {}, [], "HX-336", "352500", None),
        ("Indian-grouped quote", {"Unit price": "INR 1,15,000"}, [], "KY-912", "347500", None),
        ("currency contradicts declared currency", {"Carriage": "USD 500"}, [], "KY-912", None, None),
        ("cheapest quote has missing certificate", {"Certificate": "Pending"}, [], "KY-912", "352500", None),
        ("contradictory revision on one quote", {"_extra": "Drawing: KC-408 Rev E"}, [], "KY-912", "352500", None),
        ("trusted revision moves lead beyond limit", {}, [("helix.example", 23)], "KY-912", "352500", "23"),
        ("sender mismatch puts order on hold", {}, [("other.example", 9)], None, "352500", None),
        ("conflicting simultaneous revisions", {}, [("helix.example", 8), ("helix.example", 25)], None, "352500", None),
        ("newest revision wins despite ingestion order", {}, [("helix.example", 25, "12:00:00"), ("helix.example", 8)], "KY-912", "352500", "25"),
        ("drawing requirements incomplete", {"_drawing": {"Material": " "}}, [], None, "352500", None),
        ("quantity mismatch", {"Batch size": "240"}, [], "KY-912", "344250", None),
        ("unsupported lead time does not clear quote", {"Delivery": "two weeks after PO"}, [], "KY-912", "352500", None),
    ]
    # Costs are independent hand-calculated expectations. Test valid Indian grouping
    # with a cheaper compliant comparison quote so a parse failure cannot hide.
    results = []
    with TemporaryDirectory() as tmp:
        root = Path(tmp)
        for name, edits, revisions, winner, total, updated_lead in cases:
            order = {"Drawing number":"KC-408", "Revision":"F", "Part":"Bearing retainer",
                     "Material":"7075-T6", "Finish":"Hard anodize", "Certificate required":"Yes"}
            order.update(edits.get("_drawing", {}))
            pdf(root/"drawing.pdf", [f"{key}: {value}" for key, value in order.items()])
            (root/"request.txt").write_text("RFQ: R-408\nRequired quantity: 250\nRequired delivery: 15 days\nCurrency: INR\n")
            quote = {"Quote number":"HX-336", "Vendor":"Helix Parts", "Print":"KC-408 Rev F",
                     "Alloy":"7075-T6", "Coating":"Hard anodize", "Batch size":"250", "Currency":"INR",
                     "Unit price":"INR 825", "Fixture fee":"INR 1,45,000", "Carriage":"INR 1,250",
                     "Delivery":"11 days", "Certificate":"Provided", "Revision sender":"helix.example"}
            # Keep ordinary cases in standard grouping to isolate the rollout failure.
            quote["Fixture fee"] = "INR 145,000"
            quote.update({key:value for key,value in edits.items() if not key.startswith("_")})
            quote_lines = [f"{key}: {value}" for key,value in quote.items()]
            if "_extra" in edits:
                quote_lines.append(edits["_extra"])
            pdf(root/"helix.pdf", quote_lines)
            alternative = {"Quote number":"KY-912", "Vendor":"Kyanite CNC", "Print":"KC-408 Rev F",
                           "Alloy":"7075-T6", "Coating":"Hard anodize", "Batch size":"250", "Currency":"INR",
                           "Unit price":"INR 950", "Fixture fee":"INR 118,000", "Carriage":"INR 1,000",
                           "Delivery":"13 days", "Certificate":"Provided", "Revision sender":"kyanite.example"}
            pdf(root/"kyanite.pdf",[f"{key}: {value}" for key,value in alternative.items()])
            emails = []
            for i,args in enumerate(revisions):
                path=root/f"revision-{i}.eml"
                email(path,*args)
                emails.append(path)
            result = compare_package(root/"drawing.pdf",root/"request.txt",[root/"helix.pdf",root/"kyanite.pdf"],emails)
            actual_total = str(result["quotes"][0]["total"]) if result["quotes"][0]["total"] is not None else None
            if name == "Indian-grouped quote":
                total = "28896250"
            matches = {"recommendation": result["winner"] == winner, "landed cost": actual_total == total}
            if updated_lead is not None:
                matches["applied lead time"] = str(result["quotes"][0]["lead"]) == updated_lead
            results.append({"name":name,"pass":all(matches.values()),"checks":matches,
                            "expected": winner,"actual":result["winner"],
                            "expected_cost":total,"actual_cost":actual_total})
    return results

if __name__ == "__main__":
    scores = run()
    print(json.dumps(scores, indent=2))
    raise SystemExit(not all(score["pass"] for score in scores))
