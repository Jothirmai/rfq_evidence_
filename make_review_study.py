"""Prepare the same candidate passages for both arms of the local review study."""
import json
from pathlib import Path
from bundle_review import open_bundle

ROOT=Path(__file__).parent

if __name__=="__main__":
    result=json.loads((ROOT/"model-results"/"full-bundles.json").read_text())
    label_data=json.loads((ROOT/"evaluation"/"full-bundle-labels.json").read_text())
    study=[]
    for row in result["cases"]:
        case=row["case"]
        current=open_bundle(ROOT/"evaluation"/"bundles"/case)
        label=label_data[case]
        if current["inputs"]!=row["baseline"]["inputs"]:
            raise ValueError(f"Fixture bytes changed: {case}")
        reference=next(span for span in current["ranked"] if span["file"]==label["file"]
                       and label["needle"] in span["text"] and span["kind"]!="quoted history")
        model=row["model_first"]
        study.append({"id":case,"question":current["question"],"reference":reference["tag"],
                      "model_suggestion":model["tag"] if model else None,
                      "passages":[{key:span[key] for key in ("tag","file","page","text","kind")}
                                  for span in current["ranked"]]})
    output=ROOT/"evaluation"/"review-study-data.json"
    output.write_text(json.dumps({"version":1,"model":result["model"],"cases":study},separators=(",",":"))+"\n")
