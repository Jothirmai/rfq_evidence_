"""Local demo server. Uploaded documents are kept in a temporary directory."""
import argparse
import base64
import binascii
from decimal import Decimal
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import re
import subprocess
from tempfile import TemporaryDirectory
from urllib.parse import urlsplit, parse_qs

from buyer_case import assisted_package
from engine import compare_package
from model_review import review_package
from review_service import ReviewService

ROOT = Path(__file__).parent
DOCS = ROOT / "documents"
MAX_BODY = 12 * 1024 * 1024
REVIEWS = ReviewService()
REVIEW_PATH = re.compile(r"/api/review/([a-z0-9]+(?:-[a-z0-9]+)*)(/hint)?")


def evaluate(drawing, order, quotes, emails, use_model=False):
    if use_model:
        return review_package(
            drawing, order, quotes, emails,
            os.environ.get("RFQ_MODEL_ENDPOINT", "http://127.0.0.1:8011/v1"),
            os.environ.get("RFQ_MODEL_NAME", "qwen2.5-1.5b-q4"),
        )
    return compare_package(drawing, order, quotes, emails)


def default_result(revised, use_model=False):
    return evaluate(DOCS / "drawing-C.pdf", DOCS / "rfq.txt",
                    [DOCS / f"{vendor}.pdf" for vendor in ("atlas", "forge", "vector")],
                    [DOCS / "revision.eml"] if revised else [], use_model)


def buyer_result(mode, revised):
    paths = [DOCS / "atlas.pdf", DOCS / "forge-commercial.pdf", DOCS / "vector.pdf"]
    inputs = DOCS / "drawing-C.pdf", DOCS / "rfq.txt", paths, [DOCS / "revision.eml"] if revised else []
    if mode == "baseline":
        return compare_package(*inputs)
    if mode not in {"model", "verifier"}:
        raise ValueError("Unsupported evaluation mode")
    return assisted_package(
        *inputs,
        os.environ.get("RFQ_MODEL_ENDPOINT", "http://127.0.0.1:8011/v1"),
        os.environ.get("RFQ_MODEL_NAME", "qwen2.5-1.5b-q4"),
        exhaustive=mode == "verifier",
    )


def input_file(directory, item, suffixes, reserved):
    name = item["name"]
    if not isinstance(name, str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9 _.()-]{0,100}", name):
        raise ValueError("Use a simple filename with no path separators.")
    suffix = Path(name).suffix.lower()
    if suffix not in suffixes or name.casefold() in reserved:
        raise ValueError("File types or filenames are not valid for this group.")
    content = base64.b64decode(item["data"], validate=True)
    if not content or (suffix == ".pdf" and not content.startswith(b"%PDF-")):
        raise ValueError("Upload a valid, nonempty document.")
    path = directory / name
    path.write_bytes(content)
    reserved.add(name.casefold())
    return path


def uploaded_result(data):
    with TemporaryDirectory(prefix="rfq-docs-") as temporary:
        directory = Path(temporary)
        reserved = set()
        drawing = input_file(directory, data["drawing"], {".pdf"}, reserved)
        order = input_file(directory, data["order"], {".txt"}, reserved)
        quotes, emails = data["quotes"], data["emails"]
        if not 1 <= len(quotes) <= 8 or len(emails) > 8:
            raise ValueError("Provide one to eight quote PDFs and up to eight revision emails.")
        return evaluate(
            drawing, order,
            [input_file(directory, quote, {".pdf"}, reserved) for quote in quotes],
            [input_file(directory, email, {".eml"}, reserved) for email in emails],
            data.get("model") is True,
        )


class DemoHandler(SimpleHTTPRequestHandler):
    def send_json(self, data, status=200):
        result = json.dumps(data, default=lambda x: str(x) if isinstance(x, Decimal) else None).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(result)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(result)

    def review_api(self, match, route, start=False):
        case, hint=match.groups()
        try:
            if hint:
                revision=parse_qs(route.query).get("revision",[""])[0]
                payload=REVIEWS.status(case,revision,start=start)
                self.send_json(payload,202 if payload["status"]=="pending" else 200)
            else:
                self.send_json(REVIEWS.open(case))
        except LookupError as error:
            self.send_json({"error":str(error)},404)
        except (ValueError,OSError,subprocess.SubprocessError) as error:
            self.send_json({"error":str(error)},422)

    def do_GET(self):
        route = urlsplit(self.path)
        review=REVIEW_PATH.fullmatch(route.path)
        if review:
            self.review_api(review,route)
        elif route.path == "/api/buyer-case":
            try:
                options = parse_qs(route.query)
                mode = options.get("mode", ["verifier"])[0]
                self.send_json(buyer_result(mode, options.get("revision") == ["1"]))
            except (OSError, ValueError, subprocess.SubprocessError):
                self.send_json({"error": "Could not complete this review. No recommendation was approved."}, 503)
        elif route.path == "/api/demo":
            try:
                options = parse_qs(route.query)
                self.send_json(default_result(options.get("revision") == ["1"], options.get("model") == ["1"]))
            except (OSError, ValueError, subprocess.SubprocessError):
                self.send_json({"error": "Documents or model endpoint could not be evaluated. No decision was made."}, 503)
        elif route.path == "/" or re.fullmatch(r"/(?:index\.html|buyer\.html|full-bundles\.html|live-review\.html|study\.html|review_study\.mjs|evaluation/review-study-data\.json|evaluation/bundles/[a-z0-9-]+/[A-Za-z0-9.-]+|public-quotes\.html|demo/index\.html|demo/rfq-walkthrough\.mp4|demo/rfq-source\.zip|model-results/(?:demo|holdout|initial-baseline|external|buyer-case|public-quotes|full-bundles|full-bundles-3b)\.json|documents/[A-Za-z0-9.-]+|holdout/(?:first-run|regression|fresh-checks)\.json)", route.path):
            super().do_GET()
        else:
            self.send_error(404)

    def do_POST(self):
        route=urlsplit(self.path)
        review=REVIEW_PATH.fullmatch(route.path)
        if review and review.group(2):
            self.review_api(review,route,start=True)
            return
        if self.path != "/api/evaluate":
            self.send_error(404)
            return
        try:
            size = int(self.headers.get("Content-Length", 0))
            if not 0 < size <= MAX_BODY:
                raise ValueError("The uploaded package exceeds the request size limit or is empty.")
            self.connection.settimeout(15)
            self.send_json(uploaded_result(json.loads(self.rfile.read(size))))
        except (OSError, subprocess.SubprocessError):
            self.send_json({"error": "A document or the model endpoint could not be read. No decision was made."}, 422)
        except (ValueError, KeyError, TypeError, binascii.Error) as error:
            self.send_json({"error": str(error) or "Invalid document package."}, 400)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", type=int, default=3003)
    args = parser.parse_args()
    ThreadingHTTPServer(("127.0.0.1", args.port),
                        partial(DemoHandler, directory=str(ROOT))).serve_forever()
