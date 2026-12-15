"""Traceable extraction and conservative procurement decisions for text PDFs and EML."""
from datetime import timezone
from decimal import Decimal
from email import policy
from email.parser import BytesParser
from email.utils import parsedate_to_datetime
from pathlib import Path
import re
import subprocess

NUMBER = r"(?:\d{1,3}(?:,\d{3})+|\d{1,2}(?:,\d{2})+,\d{3}|\d+)(?:\.\d{1,2})?"
DRAWING_REF = r"([A-Z][A-Z0-9-]*-[0-9]+)\s+(?:Rev(?:ision)?\.?\s*)([A-Z0-9]+)"
QUOTE = {
    "id": r"Quote ID|Quotation|Offer number|Quote number",
    "supplier": r"Vendor|Supplier",
    "drawing": r"Drawing reference|Drawing|Print",
    "material": r"Material|Stock|Alloy",
    "finish": r"Finish|Surface treatment|Coating",
    "quantity": r"Quantity|Qty|Batch size",
    "currency": r"Currency",
    "unit": r"Unit price|Price each|Rate per part",
    "setup": r"Setup fee|Tooling|Fixture fee",
    "shipping": r"Shipping|Freight|Carriage",
    "lead": r"Lead time|Dispatch|Delivery",
    "certificate": r"Material certificate|MTC|Certificate",
    "sender": r"Revision sender",
}
REVISED = {"lead": r"Revised lead time|Updated delivery", "shipping": r"Revised freight|Updated shipping"}


def text_lines(path):
    if path.suffix.lower() == ".pdf":
        process = subprocess.run(
            ["pdftotext", "-layout", str(path), "-"],
            check=True, capture_output=True, timeout=8,
        )
        pages = process.stdout.decode("utf-8", errors="replace").split("\f")
    else:
        pages = [path.read_text()]
    return [(path.name, page, line.strip()) for page, content in enumerate(pages, 1)
            for line in content.splitlines() if line.strip()]


def lookup(lines, label, field):
    matches = []
    for document, page, line in lines:
        match = re.match(rf"^(?:{label})\s*:\s*(.*?)(?=\s{{3,}}\S|$)", line, re.I)
        if match:
            matches.append((match[1].strip(), {"document": document, "page": page, "line": line, "field": field}))
        if "   " in line:
            for column in re.split(r"\s{3,}", line)[1:]:
                match = re.fullmatch(rf"(?:{label})\s*:\s*(.+)", column, re.I)
                if match:
                    matches.append((match[1].strip(), {"document": document, "page": page, "line": column, "field": field}))
    unique = {value.casefold() for value, _ in matches if value}
    if len(unique) != 1:
        return None, [evidence for _, evidence in matches], len(unique) > 1
    return matches[0][0], [evidence for _, evidence in matches], False


def fields(lines, schema):
    values, evidence, conflicts = {}, [], []
    for field, label in schema.items():
        value, sources, conflict = lookup(lines, label, field)
        values[field] = value
        evidence.extend(sources)
        if conflict:
            conflicts.append(f"Conflicting {field} values")
    return values, evidence, conflicts


def integer(value, suffix):
    match = re.fullmatch(rf"(\d+)\s*(?:{suffix})?", value or "", re.I)
    return int(match[1]) if match and int(match[1]) > 0 else None


def money(value, currency):
    match = re.fullmatch(rf"(?:(INR|USD|EUR|₹|\$|€)\s*)?({NUMBER})", value or "", re.I)
    if not match:
        return None
    code = {"₹": "INR", "$": "USD", "€": "EUR"}.get(match[1], match[1])
    return Decimal(match[2].replace(",", "")) if not code or code.upper() == currency else None


def yes(value):
    return (value or "").casefold() in {"yes", "included", "supplied", "provided"}


def document_inputs(drawing, rfq):
    drawing_fields, drawing_sources, drawing_conflicts = fields(text_lines(drawing), {
        "drawing": r"Drawing number", "rev": r"Revision", "part": r"Part",
        "material": r"Material", "finish": r"Finish", "certificate": r"Certificate required",
        "bore": r"BORE",
    })
    order, order_sources, order_conflicts = fields(text_lines(rfq), {
        "id": r"RFQ", "quantity": r"Required quantity", "deadline": r"Required delivery", "currency": r"Currency",
    })
    order["quantity"] = integer(order["quantity"], "pcs|pieces|units")
    order["deadline"] = integer(order["deadline"], "days?")
    order["currency"] = (order["currency"] or "").upper()
    combined = drawing_fields | order
    issues = drawing_conflicts + order_conflicts
    for key in ("drawing", "rev", "part", "material", "finish", "certificate", "id", "quantity", "deadline", "currency"):
        if not combined[key]:
            issues.append(f"Required drawing or RFQ field unresolved: {key}")
    if combined["currency"] not in {"INR", "USD", "EUR"}:
        issues.append("RFQ currency unsupported")
    if (combined["certificate"] or "").casefold() not in {"yes", "no"}:
        issues.append("Certificate requirement unclear")
    return combined, drawing_sources + order_sources, issues


def quote_input(path):
    values, evidence, flags = fields(text_lines(path), QUOTE)
    reference = re.fullmatch(DRAWING_REF, values["drawing"] or "", re.I)
    values["drawing"], values["rev"] = tuple(part.upper() for part in reference.groups()) if reference else (None, None)
    values["currency"] = (values["currency"] or "").upper()
    values["quantity"] = integer(values["quantity"], "pcs|pieces|units")
    values["lead"] = integer(values["lead"], "days?")
    for cost in ("unit", "setup", "shipping"):
        values[cost] = money(values[cost], values["currency"])
    values["evidence"], values["flags"], values["file"] = evidence, flags, path.name
    if not values["id"] or not values["supplier"]:
        flags.append("Quote identity incomplete")
    return values


def read_revision(path, quotes):
    message = BytesParser(policy=policy.default).parsebytes(path.read_bytes())
    body = message.get_body(preferencelist=("plain",)) if message.is_multipart() else message
    try:
        date = parsedate_to_datetime(str(message["Date"]))
        if date.tzinfo is None:
            raise ValueError("Timezone is required")
        date = date.astimezone(timezone.utc)
    except (TypeError, ValueError):
        return None, f"{path.name} · revision date missing or invalid"
    if not body or body.get_content_type() != "text/plain":
        return None, f"{path.name} · no readable plain-text revision"
    plain = body.get_content().splitlines()
    values, sources, conflicts = fields([(path.name, 1, line) for line in plain], {
        "id": r"Quote reference|Quote ID", "supplier": r"Supplier|Vendor", **REVISED,
    })
    matches = [quote for quote in quotes if (quote["id"] or "").casefold() == (values["id"] or "").casefold()]
    addresses = getattr(message["From"], "addresses", ())
    domain = addresses[0].domain.casefold() if len(addresses) == 1 else ""
    if (len(matches) != 1 or not values["id"] or not values["supplier"] or not domain
        or domain != (matches[0]["sender"] or "").casefold()
        or values["supplier"].casefold() != (matches[0]["supplier"] or "").casefold()):
        return None, f"{path.name} · revision could not be matched to the quote and listed sender"
    target = matches[0]
    changes = {}
    for field in REVISED:
        if values[field]:
            parsed = integer(values[field], "days?") if field == "lead" else money(values[field], target["currency"])
            if parsed is None:
                conflicts.append(f"Unclear revised {field}")
            else:
                changes[field] = parsed
    if not changes or conflicts:
        return None, f"{path.name} · revision has missing, invalid or conflicting fields"
    sources.append({"document": path.name, "page": 1, "field": "revision header",
                    "line": f"{message['From']} · {message['Date']} · {message['Subject']}"})
    return (date, target, changes, sources), None


def compare_package(drawing, rfq, quote_paths, revisions, prepare_quote=quote_input, revision_reader=read_revision):
    order, input_evidence, issues = document_inputs(drawing, rfq)
    quotes = [prepare_quote(path) for path in quote_paths]
    if not quotes:
        issues.append("No supplier quotes provided")
    updates = []
    for revision in revisions:
        event, issue = revision_reader(revision, quotes)
        if issue:
            issues.append(issue)
        else:
            updates.append(event)
    history, seen = [], {}
    for date, target, changes, evidence in sorted(updates, key=lambda event: event[0]):
        for field, value in changes.items():
            key = target["file"], field, date
            if key in seen and seen[key] != value:
                issues.append(f"{target['id']} · contradictory {field} changes at the same time")
            seen[key] = value
            history.append({"quote": target["id"], "field": field, "before": str(target[field]), "after": str(value)})
            target[field] = value
            if field == "lead":
                target["lead_revised"] = True
        target["evidence"].extend(evidence)
    for quote in quotes:
        flags = quote["flags"]
        for field in ("drawing", "rev", "material", "finish", "quantity", "currency"):
            if quote[field] is None or str(quote[field]).casefold() != str(order[field]).casefold():
                flags.append(f"{field.capitalize()} · required {order[field]}, quoted {quote[field] if quote[field] else 'unresolved'}")
        if yes(order["certificate"]) and not yes(quote["certificate"]):
            flags.append("Material test certificate not confirmed")
        if any(item["field"] == "lead" and re.match(r"^Dispatch\s*:", item["line"], re.I)
               for item in quote["evidence"]) and not quote.get("lead_revised"):
            flags.append("Dispatch time does not establish buyer delivery")
        if quote["lead"] is None or (order["deadline"] and quote["lead"] > order["deadline"]):
            flags.append(f"Delivery · required within {order['deadline']} days")
        cost = [quote[key] for key in ("unit", "setup", "shipping")]
        quote["total"] = None
        if None in cost:
            flags.append("Landed cost incomplete")
        elif quote["quantity"] and quote["currency"] == order["currency"]:
            quote["total"] = cost[0] * quote["quantity"] + cost[1] + cost[2]
    eligible = sorted((quote for quote in quotes if not quote["flags"] and quote["total"] is not None),
                      key=lambda quote: (quote["total"], quote["lead"], quote["id"]))
    return {"rfq": order, "sources": input_evidence, "quotes": quotes, "changes": history,
            "issues": issues, "winner": eligible[0]["id"] if eligible and not issues else None}
