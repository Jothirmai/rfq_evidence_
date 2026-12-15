"""Summarize explicitly supplied study exports. No results are uploaded automatically."""
import argparse
import json
from pathlib import Path
from statistics import median

ROOT=Path(__file__).parent


def summarize(paths,dataset=None):
    fixtures=json.loads((dataset or ROOT/"evaluation"/"review-study-data.json").read_text())
    fixture_type=fixtures.get("fixture_type","synthetic")
    tasks={row["id"]:row for row in fixtures["cases"]}
    order={row["id"]:i for i,row in enumerate(fixtures["cases"])}
    sessions=set()
    cohorts={0:0,1:0}
    by_arm={mode:[] for mode in ("deterministic","assisted")}
    for path in paths:
        trial=json.loads(path.read_text())
        if trial["schema"]!=1 or trial["study_version"]!=fixtures["version"] or trial["model"]!=fixtures["model"]:
            raise ValueError(f"Study protocol mismatch: {path.name}")
        if (trial["fixture_type"]!=fixture_type or trial["evidence_state"]!="precomputed"
            or trial["source"]!="browser_timing" or trial.get("dataset_id")!=fixtures.get("dataset_id")):
            raise ValueError(f"Study data source mismatch: {path.name}")
        if fixture_type=="permissioned" and (trial.get("buyer_recent") is not True or trial.get("consent") is not True):
            raise ValueError(f"Participant eligibility or consent missing: {path.name}")
        identity=trial["session"]
        cohort=trial["cohort"]
        if identity in sessions or type(cohort) is not int or cohort not in cohorts:
            raise ValueError(f"Duplicate or malformed session: {path.name}")
        sessions.add(identity)
        cohorts[cohort]+=1
        rows=trial["rows"]
        if len(rows)!=len(tasks) or {row["case"] for row in rows}!=set(tasks):
            raise ValueError(f"Missing or duplicate tasks: {path.name}")
        for row in rows:
            case=row["case"]
            task=tasks[case]
            mode="deterministic" if (order[case]+cohort)%2==0 else "assisted"
            if row["mode"]!=mode:
                raise ValueError(f"Assignment mismatch: {case}")
            visible,wall=row["visible_ms"],row["wall_ms"]
            answer=row["answer"]
            if (type(visible) is not int or type(wall) is not int or not 0<=visible<=wall
                or (answer is not None and not any(s["tag"]==answer for s in task["passages"]))):
                raise ValueError(f"Invalid evidence or timing: {case}")
            by_arm[mode].append({"visible_ms":visible,"correct":answer==task["reference"],
                                 "skipped":answer is None})
    measures={}
    for mode, rows in by_arm.items():
        correct_times=[r["visible_ms"] for r in rows if r["correct"]]
        measures[mode]={"tasks":len(rows),"correct":len(correct_times),
                        "skipped":sum(r["skipped"] for r in rows),
                        "median_correct_visible_ms":median(correct_times) if correct_times else None}
    return {"participants":len(sessions),"cohorts":cohorts,"measures":measures,
            "scope":f"{fixture_type} RFQ evidence review with prepared suggestions, descriptive timing only."}


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("exports",type=Path,nargs="+")
    parser.add_argument("--dataset",type=Path)
    args=parser.parse_args()
    print(json.dumps(summarize(args.exports,args.dataset),indent=2))
