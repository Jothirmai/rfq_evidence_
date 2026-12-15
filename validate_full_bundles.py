"""Offline decision and provenance regression checks for the recorded bundle evaluation."""
import hashlib
import json
from pathlib import Path
import re
from shutil import copytree
from tempfile import TemporaryDirectory

from bundle_review import open_bundle

ROOT=Path(__file__).parent
EVAL=ROOT/"evaluation"
LABELS=json.loads((EVAL/"full-bundle-labels.json").read_text())


def run():
    stored=json.loads((ROOT/"model-results"/"full-bundles.json").read_text())
    by_id={row["case"]:row for row in stored["cases"]}
    assert set(by_id)==set(LABELS)
    for name, label in LABELS.items():
        folder=EVAL/"bundles"/name
        computed=open_bundle(folder)
        recorded=by_id[name]
        assert computed["winner"]==recorded["assisted"]["winner"]==label["expected"], name
        assert computed["drawing_changed"] and computed["released_drawing"]["revision"]=="C", name
        assert all(hashlib.sha256((folder/file["name"]).read_bytes()).hexdigest()==file["sha256"]
                   for file in recorded["baseline"]["inputs"]), name
        assert computed["ranked"][recorded["baseline_checks"]-1]["text"]==recorded["expected_evidence"]["text"], name

    with TemporaryDirectory() as work:
        root=Path(work)/"thread"
        copytree(EVAL/"bundles"/"latest-reply",root)
        reply=root/"reply-02.eml"
        raw=reply.read_bytes()
        clean=raw.replace(b"\r\n> Revised lead time: 11 calendar days",b"\r\nRevised lead time: 11 calendar days")
        assert clean!=raw
        reply.write_bytes(clean)
        j=open_bundle(root)
        assert j["winner"]=="VP-101" and [c["after"] for c in j["changes"]]==["11","18"]
        broken=re.sub(rb"^Date: [^\r\n]+",b"Date: Invalid",clean,flags=re.M)
        assert broken!=clean
        reply.write_bytes(broken)
        j=open_bundle(root)
        assert j["winner"] is None and any("unreadable revision" in issue for issue in j["issues"])

    print("8 bundle decisions, recorded hashes, release changes, unprefixed email history, invalid date hold passed")
    print("Deterministic/model-first passages:",
          sum(x["baseline_checks"] for x in stored["cases"]),
          sum(x["assisted_checks"] for x in stored["cases"]))


if __name__=="__main__":
    run()
