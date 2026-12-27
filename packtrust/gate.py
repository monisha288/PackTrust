"""Stage 2-4: abstention gate, consistency checks, escalation decision."""

from . import normalize as N
from . import validators as V
from .schema import (ABSENT, ABSTAIN, ACCEPT, CRITICAL_FIELDS, MANDATORY,
                     REVIEW, TEXT_FIELDS)

VERIFIED = "VERIFIED"
HUMAN_REVIEW = "HUMAN_REVIEW"


def gate_fields(values, transcript, rechecks=None, strict=False):
    """values: field -> printed value from the first read.
    rechecks: field -> value from an independent second read (strict mode).
    Returns field -> {value, status, reasons}."""
    out = {}
    verify = set(CRITICAL_FIELDS) | set(TEXT_FIELDS)
    for field, value in values.items():
        if N.is_absent(value):
            out[field] = {"value": "", "status": ABSENT, "reasons": []}
            continue
        if N.is_unreadable(value):
            out[field] = {"value": "", "status": ABSTAIN,
                          "reasons": ["model abstained: text not readable"]}
            continue
        reasons = []
        if field in verify:
            reasons += V.check_field(field, value)
            if not reasons and not V.evidence_supports(field, value, transcript):
                reasons.append("value not confirmed by independent transcription")
            second = (rechecks or {}).get(field)
            # an abstaining second read gives no second opinion (neutral);
            # a DIFFERENT second value always forces review.
            if (strict and second is not None and not N.is_unreadable(second)
                    and not V.is_relative_shelf_life(field, value)):
                if not N.same(field, value, second):
                    reasons.append("second read disagrees")
        out[field] = {"value": str(value),
                      "status": ACCEPT if not reasons else REVIEW,
                      "reasons": reasons}
    # cross-field rules downgrade every field they involve
    plain = {f: v["value"] for f, v in out.items() if v["status"] != ABSENT}
    for problem in V.check_cross_field(plain):
        for field in ("manufacturing_date", "expiry_date", "best_before",
                      "mrp", "unit_sale_price", "net_quantity"):
            hit = (field.split("_")[0] in problem) or (
                "price" in problem and field in ("mrp", "unit_sale_price", "net_quantity"))
            if hit and field in out and out[field]["status"] == ACCEPT:
                out[field] = {**out[field], "status": REVIEW, "reasons": [problem]}
    return out


def _status_of(fields, name):
    if name == "expiry_or_best_before":
        a = fields.get("expiry_date", {}).get("status")
        b = fields.get("best_before", {}).get("status")
        if ACCEPT in (a, b):
            return ACCEPT
        return REVIEW if REVIEW in (a, b) or ABSTAIN in (a, b) else ABSENT
    if name == "manufacturer":
        for f in ("manufacturer", "manufacturer_marketer", "marketed_by"):
            if fields.get(f, {}).get("status") == ACCEPT:
                return ACCEPT
        return fields.get("manufacturer", {}).get("status", ABSENT)
    if name == "consumer_care":
        for f in ("consumer_care", "consumer_care_phone", "email"):
            if fields.get(f, {}).get("status") in (ACCEPT, REVIEW) and fields[f]["value"]:
                return ACCEPT
        return ABSENT
    if name == "country_of_origin":
        f = fields.get("country_of_origin", {})
        if f.get("status") in (ACCEPT, REVIEW) and f.get("value"):
            return ACCEPT
        addr = " ".join(fields.get(k, {}).get("value", "") for k in
                        ("manufacturer_address", "marketed_by_address")).lower()
        return ACCEPT if "india" in addr else ABSENT
    return fields.get(name, {}).get("status", ABSENT)


def decide(fields):
    """Only a scan whose every mandatory item is ACCEPT is trusted."""
    reasons = []
    for name in MANDATORY:
        status = _status_of(fields, name)
        if status != ACCEPT:
            why = {"ABSTAIN": "unreadable", "REVIEW": "failed a check",
                   "ABSENT": "missing"}.get(status, status)
            reasons.append(f"{name.replace('_', ' ')}: {why}")
    for name, f in fields.items():
        if f["status"] == REVIEW and name in CRITICAL_FIELDS:
            reasons.append(f"{name.replace('_', ' ')}: {'; '.join(f['reasons'])}")
    reasons = list(dict.fromkeys(reasons))
    return (VERIFIED if not reasons else HUMAN_REVIEW), reasons
