"""Turn printed values into comparable canonical forms."""

import re
from datetime import date, datetime
import calendar

_MONTHS = {m.lower(): i for i, m in enumerate(calendar.month_abbr) if m}
_MONTHS.update({m.lower(): i for i, m in enumerate(calendar.month_name) if m})

NOT_FOUND = {"", "not found", "not_present", "none", "null", "n/a", "na"}
UNREADABLE = {"abstain_unreadable", "uncertain", "unreadable"}


def is_absent(value):
    return str(value if value is not None else "").strip().lower() in NOT_FOUND


def is_unreadable(value):
    return str(value or "").strip().lower() in UNREADABLE


def norm_money(value):
    text = str(value or "")
    match = re.search(r"(\d{1,6}(?:[.,]\d{1,2})?)", text.replace(" ", ""))
    if not match:
        return None
    number = match.group(1).replace(",", ".")
    try:
        return f"{float(number):.2f}"
    except ValueError:
        return None


_UNIT = {
    "g": ("g", 1), "gm": ("g", 1), "gms": ("g", 1), "gram": ("g", 1),
    "grams": ("g", 1), "kg": ("g", 1000), "kgs": ("g", 1000),
    "ml": ("ml", 1), "l": ("ml", 1000), "ltr": ("ml", 1000),
    "litre": ("ml", 1000), "liter": ("ml", 1000),
}


def norm_quantity(value):
    text = str(value or "").lower().replace(",", ".")
    match = re.search(r"(\d+(?:\.\d+)?)\s*([a-z]+)", text)
    if not match:
        return None
    unit = _UNIT.get(match.group(2))
    if not unit:
        return None
    base, factor = unit
    return f"{float(match.group(1)) * factor:g}{base}"


def parse_date(value):
    """Return (date, precision) where precision is 'day' or 'month'."""
    text = str(value or "").strip()
    text = re.sub(
        r"^(mfd?g?|exp(?:iry)?|use\s*by|best\s*before|bbe|packed\s*on)\s*[:.\-]?\s*",
        "", text, flags=re.I
    ).strip()
    if not text:
        return None

    for fmt in ("%d/%m/%Y", "%d-%m-%Y", "%d.%m.%Y", "%Y-%m-%d",
                "%d/%m/%y", "%d-%m-%y", "%d.%m.%y"):
        try:
            return datetime.strptime(text, fmt).date(), "day"
        except ValueError:
            pass

    match = re.fullmatch(r"(\d{1,2})[\s\-/.]*([A-Za-z]{3,9})[\s\-/.,]*(\d{2,4})", text)
    if match and match.group(2).lower() in _MONTHS:
        year = int(match.group(3))
        year += 2000 if year < 100 else 0
        try:
            return date(year, _MONTHS[match.group(2).lower()], int(match.group(1))), "day"
        except ValueError:
            return None

    match = re.fullmatch(r"([A-Za-z]{3,9})[\s\-/.,]*(\d{2,4})", text)
    if match and match.group(1).lower() in _MONTHS:
        year = int(match.group(2))
        year += 2000 if year < 100 else 0
        return date(year, _MONTHS[match.group(1).lower()], 1), "month"

    match = re.fullmatch(r"(\d{1,2})[/\-.](\d{4})", text)
    if match and 1 <= int(match.group(1)) <= 12:
        return date(int(match.group(2)), int(match.group(1)), 1), "month"

    return None


def norm_date(value):
    parsed = parse_date(value)
    if not parsed:
        return None
    day, precision = parsed
    return day.isoformat() if precision == "day" else day.strftime("%Y-%m")


def norm_batch(value):
    return re.sub(r"[^A-Z0-9]", "", str(value or "").upper()) or None


def norm_digits(value):
    return re.sub(r"\D", "", str(value or "")) or None


def tokens(value):
    return set(re.findall(r"[a-z0-9]+", str(value or "").lower()))


def norm_text(value):
    return " ".join(sorted(tokens(value))) or None


def canonical(field, value):
    """Canonical comparable form of a field value (None if unparseable)."""
    if is_absent(value) or is_unreadable(value):
        return None
    if field in ("mrp", "unit_sale_price"):
        return norm_money(value)
    if field == "net_quantity":
        return norm_quantity(value)
    if field in ("manufacturing_date", "expiry_date", "best_before"):
        return norm_date(value)
    if field == "batch_number":
        return norm_batch(value)
    if field == "barcode":
        return norm_digits(value)
    return norm_text(value)


def same(field, a, b, threshold=0.8):
    """True if two printed values mean the same thing."""
    ca, cb = canonical(field, a), canonical(field, b)
    if ca is None or cb is None:
        return False
    if field in ("product_name", "manufacturer", "manufacturer_address"):
        ta, tb = set(ca.split()), set(cb.split())
        return bool(ta and tb) and len(ta & tb) / len(ta | tb) >= threshold
    return ca == cb
