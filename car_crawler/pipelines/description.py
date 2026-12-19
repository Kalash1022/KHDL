"""Conservative description claims and auditable missing-field recovery."""

from collections import Counter
from decimal import Decimal
import re
import unicodedata

from car_crawler.pipelines.vehicle import capacity_l
from car_crawler.utils.text import clean_text, fold


AUDIT_FIELDS = ("observation_id", "source", "listing_id", "field", "action", "reported_value",
                "description_value", "result_value", "excerpt", "source_file", "response_file")
NUMBER = r"\d+(?:[.,]\d+)*"
ODOMETER = r"(?:odo(?:meter)?|cong to met|so\s*km(?:\s*da di)?|quang duong(?:\s*da di)?|km\s*da di|km(?=\s*[:=])|da di|da chay|xe di|xe chay|luot)"
MILEAGE = re.compile(
    rf"\b{ODOMETER}\s*[:=]?\s*(?:zin\s*[:=]?\s*)?"
    rf"(?P<number>{NUMBER})(?P<short>v\d{{1,3}}\b)?\s*"
    r"(?P<unit>van(?:\s*km)?|v\b|nghin(?:\s*km)?|ngan(?:\s*km)?|k(?:\s*km)?|km|kilomet(?:ers?)?)?"
    r"(?!\w|[.,]\d)(?!\s*\d)(?!\s*(?:[-–~/]|den|toi|hoac)\s*\d)"
    r"(?!\s*/\s*(?:ngay|nam|thang|tuan)\b)"
)
PATTERNS = {
    "seats": [(re.compile(r"(?<![\w.,])([1-9]\d?)\s*cho(?: ngoi)?\b"), lambda m: int(m[1]))],
    "engine_capacity_l": [(re.compile(rf"\b(?:dung tich(?: dong co)?|dong co|may(?: xang| dau)?)\s*[:=\-]?\s*({NUMBER}\s*(?:lit|l|cc|cm3))\b"), lambda m: capacity_l(m[1]))],
    "year": [(re.compile(r"\b(?:nam san xuat|san xuat|nam sx|sx)\s*[:=\-]?\s*((?:19|20)\d{2})\b"), lambda m: int(m[1]))],
    "fuel": [(re.compile(r"\b(?:nhien lieu\s*[:=]?\s*|may\s+|dong co\s+)(xang|dau|dien|hybrid)\b"),
              lambda m: {"xang": "gasoline", "dau": "diesel", "dien": "electric", "hybrid": "hybrid"}[m[1]]),
             (re.compile(r"\b(?:hybrid|phev|lai dien)\b"), lambda m: "hybrid")],
    "transmission": [(re.compile(r"\b(so tu dong|so san|so tay|hop so cvt|hop so dct)\b"),
                      lambda m: {"so tu dong": "automatic", "so san": "manual", "so tay": "manual", "hop so cvt": "cvt", "hop so dct": "dct"}[m[1]])],
}


def _excluded_context(text, start):
    prefix = text[max(0, start - 65):start]
    clause = re.split(r"[;!\n]", prefix)[-1]
    return (bool(re.search(r"\b(?:khong(?: phai| co)?|chua)\s*(?:la\s+)?(?:xe\s+)?$", clause))
            or bool(re.search(r"\b(?:bao hanh|bao duong|thay dau|dinh ky|chu ky|moi|toi da|khoang|gan|hon|duoi)\s*[:=\-]?\s*$", clause)))


def _kilometres(match):
    # Imported at call time because normalization invokes this recovery step.
    from car_crawler.pipelines.normalizer import quantity
    number, shorthand, unit = match["number"], match["short"], match["unit"]
    if shorthand:
        if unit or not number.isdigit():
            return None
        amount = (Decimal(number) + Decimal("0." + shorthand[1:])) * 10_000
        return int(amount) if amount == amount.to_integral_value() else None
    if unit:
        unit = "van" if unit == "v" else unit
        return quantity(number + " " + re.sub(r"\bkilomet(?:ers?)?\b", "km", unit), "mileage")
    # An unqualified 'odo 38' does not establish whether the seller meant 38k.
    value = quantity(number, "mileage")
    return value if value is not None and value >= 1000 else None


def description_claims(description):
    if not isinstance(description, str) or not description.strip():
        return {}
    original = unicodedata.normalize("NFC", clean_text(description))
    text = fold(original)
    claims = {}
    for field, patterns in {"mileage": [(MILEAGE, _kilometres)], **PATTERNS}.items():
        candidates = []
        for pattern, convert in patterns:
            for match in pattern.finditer(text):
                if _excluded_context(text, match.start()):
                    continue
                # Do not interpret a leading minus, a range or a phone number.
                if match.start() and text[match.start()-1] in "0123456789":
                    continue
                value = convert(match)
                if value is None or (field == "mileage" and not 0 < value <= 2_000_000):
                    continue
                if field == "seats" and not 1 <= value <= 99:
                    continue
                candidates.append({"value": value, "excerpt": original[match.start():match.end()].strip()})
        if candidates:
            claims[field] = candidates
    return claims


def recover_description_fields(item, raw):
    claims = description_claims(raw.get("description"))
    events = []
    # Fuel is applied before capacity, so electric vehicles keep capacity absent.
    for field in ("year", "mileage", "seats", "fuel", "transmission", "engine_capacity_l"):
        candidates = claims.get(field, [])
        if not candidates or (field == "engine_capacity_l" and item.get("fuel") == "electric"):
            continue
        values = list(dict.fromkeys(candidate["value"] for candidate in candidates))
        original = item.get(field)
        # Retain the explicit claim but never silently fill an implausible engine size.
        if field == "engine_capacity_l" and any(value > 8 or value < 0.5 for value in values):
            events.append({"field": field, "action": "suspicious", "reported_value": original,
                           "description_value": values[0] if len(values) == 1 else values,
                           "result_value": original, "excerpt": " | ".join(dict.fromkeys(c["excerpt"] for c in candidates))})
            continue
        zero_placeholder = field == "mileage" and original == 0 and item.get("condition") == "used"
        if len(values) != 1:
            action = "ambiguous"
        elif original is None or zero_placeholder:
            action = "filled_zero" if zero_placeholder else "filled"
            item[field] = values[0]
        elif original != values[0]:
            action = "conflict"
        else:
            continue
        events.append({"field": field, "action": action, "reported_value": original,
                       "description_value": values[0] if len(values) == 1 else values,
                       "result_value": item.get(field), "excerpt": " | ".join(dict.fromkeys(c["excerpt"] for c in candidates))})
    return events


def description_summary(rows):
    filled, issues = Counter(), Counter()
    for row in rows:
        for flag in row.get("quality_flags", []):
            if flag.startswith("description_filled_"):
                filled[flag.removeprefix("description_filled_")] += 1
            elif flag.startswith(("description_conflict_", "description_ambiguous_")):
                issues[flag] += 1
    return {"filled_by_field": dict(sorted(filled.items())), "issues": dict(sorted(issues.items()))}
