"""Deterministic sanity checks. No model calls: pure Python rules."""

import re
from . import normalize as N


def ean13_valid(digits):
    if not digits or len(digits) != 13 or not digits.isdigit():
        return False
    total = sum(int(d) * (3 if i % 2 else 1) for i, d in enumerate(digits[:12]))
    return (10 - total % 10) % 10 == int(digits[12])


RELATIVE_RE = re.compile(r"(\d{1,2})\s*(month|year|day)s?", re.I)


def is_relative_shelf_life(field, value):
    """'Best before 24 months from the date of manufacture' style statements."""
    return field == "best_before" and bool(RELATIVE_RE.search(str(value or "")))


def ean8_valid(d):
    if not d or len(d) != 8 or not d.isdigit():
        return False
    t = sum(int(c) * (3 if i % 2 == 0 else 1) for i, c in enumerate(d[:7]))
    return (10 - t % 10) % 10 == int(d[7])


def upca_valid(d):
    if not d or len(d) != 12 or not d.isdigit():
        return False
    t = sum(int(c) * (3 if i % 2 == 0 else 1) for i, c in enumerate(d[:11]))
    return (10 - t % 10) % 10 == int(d[11])


def check_field(field, value):
    """Return a list of problems (empty list = passes)."""
    problems = []
    if is_relative_shelf_life(field, value):
        return problems
    canon = N.canonical(field, value)

    if field in ("mrp", "unit_sale_price"):
        if canon is None:
            problems.append("price is not a valid number")
        elif not (0 < float(canon) < 100000):
            problems.append("price outside plausible range")
    elif field == "net_quantity":
        if canon is None:
            problems.append("quantity has no valid number and unit")
    elif field in N_DATE_FIELDS:
        if canon is None:
            problems.append("date could not be parsed")
        else:
            year = int(canon[:4])
            if not (2000 <= year <= 2100):
                problems.append("date year is implausible")
    elif field == "barcode":
        if re.search(r"[^0-9\s\-]", str(value)):
            problems.append("barcode contains non-digit characters")
        elif canon is None or len(canon) not in (8, 12, 13):
            problems.append("barcode has the wrong length")
        elif len(canon) == 13 and not ean13_valid(canon):
            problems.append("barcode check digit is wrong")
        elif len(canon) == 12 and not upca_valid(canon):
            problems.append("barcode check digit is wrong")
        elif len(canon) == 8 and not ean8_valid(canon):
            problems.append("barcode check digit is wrong")
    elif field == "batch_number":
        if canon is None or len(canon) < 3:
            problems.append("batch code too short")
    return problems


N_DATE_FIELDS = ("manufacturing_date", "expiry_date", "best_before")


def check_cross_field(values):
    """Checks that involve more than one field. values: field -> printed value."""
    problems = []
    mfg = N.parse_date(values.get("manufacturing_date"))
    for end_field in ("expiry_date", "best_before"):
        end = N.parse_date(values.get(end_field))
        if mfg and end and end[0] < mfg[0]:
            problems.append(
                f"{end_field.replace('_', ' ')} is earlier than manufacturing date"
            )
    mrp = N.norm_money(values.get("mrp"))
    unit = N.norm_money(values.get("unit_sale_price"))
    qty = N.norm_quantity(values.get("net_quantity"))
    if mrp and unit and qty:
        match = re.match(r"([\d.]+)(g|ml)", qty)
        if match and float(match.group(1)) > 0:
            per_g = float(mrp) / float(match.group(1))
            printed = float(unit)
            if printed > 0 and not (
                abs(printed - per_g) / per_g < 0.03
                or abs(printed - per_g * 100) / (per_g * 100) < 0.03
                or abs(printed - per_g * 1000) / (per_g * 1000) < 0.03
            ):
                problems.append("unit price does not match MRP and quantity")
    return problems


def evidence_supports(field, value, transcript):
    """The value must be visible in an independent transcription of the page."""
    if not transcript:
        return False
    if is_relative_shelf_life(field, value):
        n = RELATIVE_RE.search(str(value)).group(1)
        return bool(re.search(rf"\b{n}\s*(month|year|day)", transcript.lower()))
    canon = N.canonical(field, value)
    if canon is None:
        return False
    text = transcript.lower()
    compact = re.sub(r"[^a-z0-9]", "", text)
    if field in ("mrp", "unit_sale_price"):
        return any(N.norm_money(m) == canon for m in re.findall(r"\d[\d.,]*", text))
    if field == "net_quantity":
        return any(
            N.norm_quantity(m) == canon
            for m in re.findall(r"\d+(?:[.,]\d+)?\s*[a-z]{1,6}", text)
        )
    if field in N_DATE_FIELDS:
        digits = re.sub(r"\D", "", str(value))
        year = canon[:4]
        return bool(digits) and year in compact and (
            digits in re.sub(r"\D", "", text) or _date_tokens_present(value, text)
        )
    if field == "batch_number":
        return canon.lower() in compact
    if field == "barcode":
        return canon in re.sub(r"\D", "", text)
    needed = N.tokens(value)
    return bool(needed) and len(needed & N.tokens(transcript)) / len(needed) >= 0.8


def _date_tokens_present(value, text):
    parsed = N.parse_date(value)
    if not parsed:
        return False
    day, precision = parsed
    month_hits = [
        name for name, number in N._MONTHS.items()
        if number == day.month and len(name) == 3
    ]
    has_month = any(m in text for m in month_hits) or f"{day.month:02d}" in text
    has_day = precision == "month" or f"{day.day:02d}" in text or str(day.day) in text
    return has_month and has_day
