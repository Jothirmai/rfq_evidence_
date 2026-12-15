"""Bounded asynchronous suggestions for explicitly opened, bundled demo reviews."""
from collections import OrderedDict
from concurrent.futures import ThreadPoolExecutor
from dataclasses import asdict
from hashlib import sha256
import json
from pathlib import Path
import re
from threading import Lock
from time import monotonic

from bundle_review import ENDPOINT, MODEL, Span, get_suggestion, open_bundle

ROOT = Path(__file__).parent
FIXTURES = ROOT / "evaluation" / "bundles"
CODE_VERSION = sha256(b"".join(
    (ROOT / name).read_bytes() for name in ("engine.py","bundle_review.py","buyer_case.py","review_service.py")
)).hexdigest()
CASE_ID = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")
VERSION_ID = re.compile(r"[0-9a-f]{64}")


def fingerprint(decision, config_hash):
    return sha256(json.dumps({
        "code":CODE_VERSION, "config":config_hash, "inputs":decision["inputs"],
        "question":decision["question"], "model":MODEL, "endpoint":ENDPOINT,
    },sort_keys=True).encode()).hexdigest()


class ReviewService:
    def __init__(self, infer=get_suggestion, opener=open_bundle, *, capacity=8, workers=1, ttl=900):
        self.infer = infer
        self.opener = opener
        self.capacity = capacity
        self.ttl = ttl
        self.lock = Lock()
        self.snapshots = OrderedDict()
        self.jobs = OrderedDict()
        self.pool = ThreadPoolExecutor(max_workers=workers,thread_name_prefix="rfq-evidence")

    def _prune(self, now):
        for key, entry in list(self.jobs.items()):
            if entry["status"] != "pending" and now-entry["updated"]>self.ttl:
                del self.jobs[key]
        for key, entry in list(self.snapshots.items()):
            if now-entry["created"]>self.ttl:
                del self.snapshots[key]

    def open(self, case):
        folder=FIXTURES/case
        if not CASE_ID.fullmatch(case) or not (folder/"bundle.json").is_file():
            raise LookupError("Unknown review fixture")
        config=(folder/"bundle.json").read_bytes()
        decision=self.opener(folder)
        revision=fingerprint(decision,sha256(config).hexdigest())
        ranked=tuple(Span(**span) for span in decision["ranked"][:22])
        with self.lock:
            now=monotonic()
            self._prune(now)
            self.snapshots[(case,revision)]={"created":now,"question":decision["question"],"ranked":ranked}
            self.snapshots.move_to_end((case,revision))
            while len(self.snapshots)>self.capacity*4:
                self.snapshots.popitem(last=False)
        # The worker never receives the decision object.
        return {"case":case,"revision":revision,"winner":decision["winner"],
                "issues":decision["issues"],"question":decision["question"],"ranked":[asdict(s) for s in ranked]}

    def status(self,case,revision,start=False):
        if not VERSION_ID.fullmatch(revision):
            raise ValueError("Supply a valid review revision")
        key=(case,revision)
        with self.lock:
            now=monotonic()
            self._prune(now)
            snapshot=self.snapshots.get(key)
            if snapshot is None:
                raise LookupError("Open this review again before requesting evidence")
            if key in self.jobs:
                entry=self.jobs[key]
                return {"revision":revision,"status":entry["status"],"source":entry.get("source")}
            if not start:
                return {"revision":revision,"status":"idle","source":None}
            while len(self.jobs)>=self.capacity:
                terminal=next((k for k,v in self.jobs.items() if v["status"]!="pending"),None)
                if terminal is None:
                    return {"revision":revision,"status":"busy","source":None}
                del self.jobs[terminal]
            self.jobs[key]={"updated":now,"status":"pending"}
            self.pool.submit(self._complete,key,snapshot["ranked"],snapshot["question"])
            return {"revision":revision,"status":"pending","source":None}

    def _complete(self,key,candidates,question):
        source=None
        state="unavailable"
        try:
            selected=self.infer(candidates,question)
            reference=next((span for span in candidates if span.tag==selected),None)
            if reference is not None:
                state="ready"
                source=asdict(reference)
            elif selected=="NONE":
                state="abstained"
        except (OSError,ValueError,TypeError,KeyError):
            # The deterministic decision remains available after a provider error.
            pass
        finally:
            with self.lock:
                self.jobs[key]={"updated":monotonic(),"status":state,"source":source}

    def close(self):
        self.pool.shutdown(wait=True,cancel_futures=True)
