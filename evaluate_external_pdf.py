"""Read the full independent Untax CNC template, reconcile values, and record provenance."""
import argparse
from decimal import Decimal
import hashlib
import json
from pathlib import Path
import re
from time import monotonic

from bundle_review import Span, get_suggestion
from engine import text_lines

SOURCE="https://untax.io/api/v1/documents/precision-cnc-machining-manufacturing-rfq-quote-first-article-inspection/sample.pdf"
ROOT=Path(__file__).parent
QUESTION="Which row contains the revision of the actual PN-4409-B machined part, rather than the First Article standard or drawing header?"


def matched(lines, pattern):
    matches=[(file,page,line,re.search(pattern,line,re.I)) for file,page,line in lines]
    found=[(file,page,line,match) for file,page,line,match in matches if match]
    if len(found)!=1:
        raise ValueError(f"Expected one independent-template evidence row for {pattern}")
    return found[0]


def evaluate(path, *, use_model):
    start=monotonic()
    lines=text_lines(path)
    revision=matched(lines,r"PN-4409-B Rev ([A-Z]), Certified")
    breakdown={
        "setup":matched(lines,r"NRE Setup\s+\$([0-9,.]+)\s*$"),
        "machining":matched(lines,r"250 Pcs @ \$48\.20\s+\$([0-9,.]+)\s*$"),
        "finish":matched(lines,r"250 Pcs @ \$4\.80\s+\$([0-9,.]+)\s*$"),
        "quality":matched(lines,r"Included QA Pack\s+\$([0-9,.]+)\s*$"),
    }
    total=matched(lines,r"PRODUCTION LOT \(250\s+\$([0-9,.]+)\s*$")
    def amount(group):
        return Decimal(group[3][1].replace(",",""))
    reconciled=sum(map(amount,breakdown.values()),Decimal("0"))
    assert amount(total)==reconciled==Decimal("14850.00") and revision[3][1]=="D"
    template={"source":SOURCE,"source_kind":"Independently published fillable template sample",
              "file_sha256":hashlib.sha256(path.read_bytes()).hexdigest(),"pages":len({page for _,page,_ in lines}),"lines":len(lines),
              "part":"PN-4409-B","verified_part_revision":revision[3][1],"revision_page":revision[1],
              "extended_cost_usd":{field:str(amount(group)) for field,group in breakdown.items()},
              "reconciled_total_usd":str(reconciled),"quantity":250,"effective_unit_usd":str(reconciled/250),
              "computer_seconds":round(monotonic()-start,3),"purchasing_decision":"Review only · sample document"}
    if use_model:
        t=monotonic()
        candidates=[Span(f"E{i:03}",file,page,line,"PDF","") for i,(file,page,line) in enumerate(lines,1)
                    if re.search(r"PN-4409|REVISION|AS9102|REV [CD]|HDE-2026",line,re.I)]
        pick=get_suggestion(candidates,QUESTION)
        row=next((span for span in candidates if span.tag==pick),None)
        part_at_revision = re.compile(r"PN-4409-B\s*\(?REV\s+D\b",re.I)
        template["model"]={"candidate_count":len(candidates),"citation":pick,
                           "supports_part_revision": row is not None and bool(part_at_revision.search(row.text)),
                           "selected_excerpt": row.text[:72].rstrip() if row else None,
                           "selected_page":row.page if row else None,"computer_seconds":round(monotonic()-t,3)}
    return template


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("pdf",type=Path);parser.add_argument("--model",action="store_true")
    args=parser.parse_args()
    result=evaluate(args.pdf,use_model=args.model)
    report=json.dumps(result,indent=2)+"\n"
    (ROOT/"model-results"/"external-cnc-template.json").write_text(report)
    print(report)
