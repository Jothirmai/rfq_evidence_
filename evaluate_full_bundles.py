"""Exercise full fixture packages and compare buyer citations without changing award decisions."""
import argparse
import json
from pathlib import Path
from time import monotonic

from bundle_review import MODEL, open_bundle, serialize

ROOT=Path(__file__).parent
EVAL=ROOT/"evaluation"
RESULT=ROOT/"model-results"/"full-bundles.json"


def match(label, span):
    return span["file"]==label["file"] and label["needle"].casefold() in span["text"].casefold() and span["kind"]!="quoted history"


def position(label, spans):
    for index,span in enumerate(spans,1):
        if match(label,span):
            return index
    raise ValueError(f"Missing pre-labeled source {label}")


def run(output=RESULT):
    labels=json.loads((EVAL/"full-bundle-labels.json").read_text())
    rows=[]
    for case,label in labels.items():
        bundle=EVAL/"bundles"/case
        start=monotonic()
        baseline=open_bundle(bundle)
        base_elapsed=round(monotonic()-start,3)
        start=monotonic()
        assisted=open_bundle(bundle,use_model=True)
        model_elapsed=round(monotonic()-start,3)
        assert baseline["winner"]==assisted["winner"]==label["expected"]
        assert baseline["drawing_changed"]
        ranked=baseline.pop("ranked")
        assisted.pop("ranked")
        selected=assisted["model_pick"]
        first=ranked[:1]
        suggested=[selected]+[span for span in ranked if span["tag"]!=selected["tag"]] if selected else ranked
        row={"case":case,"title":json.loads((bundle/"bundle.json").read_text())["title"],
             "decision_matches":True,"expected_winner":label["expected"],
             "expected_evidence":next(span for span in ranked if match(label,span)),
             "baseline_first":first[0],"model_first":selected,
             "baseline_checks":position(label,ranked),"assisted_checks":position(label,suggested),
             "baseline_seconds":base_elapsed,"assisted_seconds":model_elapsed,
             "model_candidate_pool":assisted["candidates"],"indexed_passages":len(ranked),
             "baseline":baseline,"assisted":assisted}
        rows.append(row)
        output.write_text(serialize({"model":MODEL,"fixture_type":"Synthetic full document bundles",
                                    "unit":"passages inspected to reach labeled evidence",
                                    "cases":rows})+"\n")
        print(case,row["baseline_checks"],row["assisted_checks"],row["assisted_seconds"],flush=True)
    return rows


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--output",type=Path,default=RESULT)
    run(parser.parse_args().output)
