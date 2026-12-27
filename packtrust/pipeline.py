"""The four stages, end to end."""

import json
import re

from . import prompts as P
from . import normalize as N
from .gate import HUMAN_REVIEW, VERIFIED, decide, gate_fields
from .schema import ABSTAIN, ACCEPT, CRITICAL_FIELDS, REVIEW


def parse_json(text):
    """Tolerant JSON parse. Returns dict or None (never guesses)."""
    if not text:
        return None
    text = re.sub(r"```(?:json)?", "", str(text)).strip()
    start, end = text.find("{"), text.rfind("}")
    if start < 0 or end <= start:
        return None
    try:
        data = json.loads(text[start:end + 1])
    except ValueError:
        return None
    return data if isinstance(data, dict) else None


def _clean(answer):
    return str(answer or "").strip().strip('"').strip()


def read_single(backend, image, mode="standard"):
    """Stage 1 (read) + Stage 2/3 (gate) for ONE image."""
    raw = {}
    try:
        raw["pass_a"] = backend.generate([image], P.SINGLE_SCAN)
        raw["transcript"] = backend.generate([image], P.TRANSCRIBE)
    except Exception as exc:  # model unreachable or no cache: never guess
        return _failed(f"model call failed: {exc}")
    data = parse_json(raw["pass_a"])
    if data is None:
        return _failed("model returned unparseable output", raw)
    values = {k: data.get(k, "NOT_PRESENT") for k in P.FIELD_KEYS}
    rechecks = {}
    if mode == "strict":
        for field in P.FIELD_QUESTIONS:
            try:
                rechecks[field] = _clean(backend.generate([image], P.field_prompt(field)))
            except Exception:
                rechecks[field] = ""
        raw["rechecks"] = rechecks
    fields = gate_fields(values, raw["transcript"], rechecks, strict=(mode == "strict"))
    verdict, reasons = decide(fields)
    return {"fields": fields, "verdict": verdict, "reasons": reasons, "raw": raw}


def _failed(reason, raw=None):
    return {"fields": {}, "verdict": HUMAN_REVIEW, "reasons": [reason],
            "raw": raw or {}}


def read_multi(backend, images, mode="standard"):
    """360-degree scan: read every side, merge, and force review on conflicts."""
    reports = [read_single(backend, img, mode) for img in images]
    merged, conflicts = {}, []
    for field in P.FIELD_KEYS:
        seen = [(i, r["fields"][field]) for i, r in enumerate(reports)
                if field in r["fields"] and r["fields"][field]["status"] in (ACCEPT, REVIEW)
                and r["fields"][field]["value"]]
        accepted = [x for x in seen if x[1]["status"] == ACCEPT]
        if accepted:
            first = accepted[0][1]
            clash = [x for x in seen if not N.same(field, first["value"], x[1]["value"])]
            if clash:
                merged[field] = {"value": first["value"], "status": REVIEW,
                                 "reasons": ["sides disagree on this field"]}
                conflicts.append(f"{field.replace('_', ' ')}: sides disagree")
            else:
                merged[field] = first
        elif seen:
            merged[field] = seen[0][1]
        else:
            statuses = [r["fields"][field] for r in reports if field in r["fields"]]
            ab = [s for s in statuses if s["status"] == ABSTAIN]
            merged[field] = ab[0] if ab else {"value": "", "status": "ABSENT", "reasons": []}
    # cross-field rules now run across fields that came from different sides
    from .gate import gate_fields as _g  # noqa: F401  (kept for clarity)
    verdict, reasons = decide(merged)
    reasons = list(dict.fromkeys(conflicts + reasons))
    if conflicts:
        verdict = HUMAN_REVIEW
    return {"fields": merged, "verdict": verdict, "reasons": reasons,
            "sides": [r["verdict"] for r in reports],
            "raw": [r["raw"] for r in reports]}


def baseline_read(backend, image):
    """UNVERIFIED baseline: trust Pass A completely (what most apps do)."""
    try:
        data = parse_json(backend.generate([image], P.SINGLE_SCAN)) or {}
    except Exception:
        data = {}
    return {k: ("" if N.is_absent(data.get(k)) or N.is_unreadable(data.get(k))
                else str(data.get(k))) for k in P.FIELD_KEYS}
