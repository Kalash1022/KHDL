"""Conservative extraction of vehicle attributes, including legacy raw records."""

import math
import re

from car_crawler.utils.text import clean_text, fold


def condition(value):
    text = fold(value).rstrip("/").rsplit("/", 1)[-1]
    return {
        "used": "used", "usedcondition": "used", "xe da dung": "used",
        "da su dung": "used", "da qua su dung": "used", "xe cu": "used",
        "new": "new", "newcondition": "new", "xe moi": "new", "moi": "new",
    }.get(text)


def seats(value):
    if isinstance(value, bool):
        return None
    match = re.fullmatch(r"(\d{1,3})(?:\s*(?:cho(?: ngoi)?|seats?))?", fold(value))
    return int(match[1]) if match and int(match[1]) > 0 else None


def capacity_l(value, explicit_litres=False):
    if value is None or isinstance(value, bool):
        return None
    text = fold(value)
    match = re.search(r"(?<![\w.,])(\d+(?:[.,]\d+)?)\s*(l|lit|litre|litres|liter|liters|cc|cm3)\b", text)
    if match:
        number = match[1]
        if match[2] in ("cc", "cm3") and re.fullmatch(r"\d{1,3}[.,]\d{3}", number):
            number = number.replace(",", "").replace(".", "")
        result = float(number.replace(",", "."))
        if match[2] in ("cc", "cm3"):
            result /= 1000
    elif explicit_litres and re.fullmatch(r"\d+(?:[.,]\d+)?", text):
        result = float(text.replace(",", "."))
    else:
        return None
    return result if math.isfinite(result) and result > 0 else None


def trim_from_title(title, brand, model, year):
    """Only strip an anchored Bonbanh title with known brand/model/year."""
    if not all((brand, model, year)):
        return None

    def words(value):
        return r"[\s_-]+".join(re.escape(part) for part in re.split(r"[\s_-]+", clean_text(value)))

    pattern = r"(?:Xe\s+)?" + words(brand) + r"\s+" + words(model) + r"(?:\s+(.+?))?\s+" + re.escape(str(year))
    match = re.fullmatch(pattern, clean_text(title), re.I)
    if not match:
        return None
    return clean_text(match[1]) or None


def vehicle_fields(raw, fuel=None):
    attrs = raw.get("attributes_raw")
    attrs = attrs if isinstance(attrs, dict) else {}

    def attribute(key, *aliases):
        if raw.get(key) not in (None, ""):
            return raw[key]
        return next((attrs[name] for name in aliases if attrs.get(name) not in (None, "")), None)

    engine = attribute("engine_capacity_l", "dong co")
    trim = clean_text(raw.get("trim")) or None
    if trim is None and raw.get("source") == "bonbanh":
        trim = trim_from_title(raw.get("title"), raw.get("brand"), raw.get("model"), raw.get("year"))
    return {
        "condition": condition(attribute("condition", "tinh trang", "condition_ad")),
        "seats": seats(attribute("seats", "so cho ngoi", "carseats")),
        "engine_capacity_l": None if fuel == "electric" else capacity_l(engine, explicit_litres=raw.get("engine_capacity_l") not in (None, "")),
        "trim": trim,
    }
