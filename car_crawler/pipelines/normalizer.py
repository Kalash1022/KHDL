from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation
import re

from car_crawler.utils.text import clean_text, fold
from car_crawler.utils.url import normalize_url
from car_crawler.pipelines.vehicle import vehicle_fields
from car_crawler.pipelines.description import recover_description_fields


SCHEMA_VERSION = 2
SCHEMA = (
    "source", "listing_id", "title", "brand", "model", "year", "price", "mileage",
    "fuel", "transmission", "body_type", "origin", "location", "seller_type",
    "posted_at", "url", "image", "crawl_time",
    "condition", "seats", "engine_capacity_l", "trim",
)

BRANDS = {fold(name): name for name in (
    "Toyota", "Honda", "Ford", "Hyundai", "Kia", "Mazda", "Mitsubishi", "VinFast",
    "Mercedes Benz", "BMW", "Audi", "Lexus", "Chevrolet", "Suzuki", "Nissan", "Isuzu",
    "Volkswagen", "Peugeot", "Subaru", "Land Rover", "Porsche", "Volvo", "MG", "BYD",
)}
BRANDS.update({"mercedes-benz": "Mercedes Benz", "landrover": "Land Rover"})


def decimal_number(text):
    if re.fullmatch(r"[+-]?\d{1,3}(?:[.,]\d{3})+", text):
        text = text.replace(",", "").replace(".", "")
    elif "," in text and "." in text:
        if text.rfind(",") > text.rfind("."):
            text = text.replace(".", "").replace(",", ".")
        else:
            text = text.replace(",", "")
    else:
        text = text.replace(",", ".")
    return Decimal(text)


def quantity(value, kind):
    if value is None or isinstance(value, bool):
        return None
    if isinstance(value, (int, float, Decimal)):
        try:
            result = Decimal(str(value))
            return int(result) if result.is_finite() and result == result.to_integral_value() else None
        except (ValueError, InvalidOperation, OverflowError):
            return None
    text = fold(value).strip()
    text = re.sub(r"(?:vnd|dong|₫|đ|km)\b|₫", "", text).strip()
    text = re.sub(r"\s+d$", "", text).strip()
    scales = {"ty": 1_000_000_000, "ti": 1_000_000_000, "trieu": 1_000_000, "tr": 1_000_000,
              "van": 10000, "nghin": 1000, "ngan": 1000, "k": 1000}
    units = r"ty|ti|trieu|tr|nghin|ngan|k" if kind == "price" else r"van|nghin|ngan|k"
    pattern = re.compile(r"([+-]?\d+(?:[.,]\d+)*)\s*(" + units + r")\b")
    try:
        matches = list(pattern.finditer(text))
        if matches:
            if pattern.sub("", text).strip():
                return None
            result = sum((decimal_number(match[1]) * scales[match[2]] for match in matches), Decimal(0))
        else:
            if not re.fullmatch(r"[+-]?\d+(?:[.,]\d+)*", text):
                return None
            result = decimal_number(text)
        return int(result) if result.is_finite() and result == result.to_integral_value() else None
    except (InvalidOperation, ValueError, OverflowError):
        return None


def categorical(value, mapping, contains=False):
    text = fold(value)
    if not text or re.fullmatch(r"\d+", text):
        return None
    if text in mapping:
        return mapping[text]
    if contains:
        for key, result in mapping.items():
            if key in text:
                return result
    return clean_text(value).lower()


def posted_date(value):
    if value is None:
        return None
    try:
        if isinstance(value, (float, int)) or str(value).isdigit():
            stamp = float(value)
            if stamp > 100_000_000_000:
                stamp /= 1000
            return datetime.fromtimestamp(stamp, timezone.utc).isoformat()
        text = clean_text(value)
        for pattern in ("%d/%m/%Y", "%Y-%m-%d"):
            try:
                return datetime.strptime(text, pattern).date().isoformat()
            except ValueError:
                pass
        return datetime.fromisoformat(text.replace("Z", "+00:00")).isoformat()
    except (ValueError, OverflowError, OSError):
        return None


def normalize_item(raw):
    item = {key: raw.get(key) for key in SCHEMA}
    for key in ("source", "listing_id", "title", "brand", "model", "location"):
        item[key] = clean_text(item[key]) or None
    if item["brand"]:
        item["brand"] = BRANDS.get(fold(item["brand"]), item["brand"])
    aliases = {"ha noi": "Hà Nội", "hanoi": "Hà Nội", "tp hcm": "TP Hồ Chí Minh",
               "tp ho chi minh": "TP Hồ Chí Minh", "ho chi minh": "TP Hồ Chí Minh", "hcm": "TP Hồ Chí Minh"}
    if item["location"]:
        item["location"] = aliases.get(fold(item["location"]), item["location"])
    year_text = clean_text(raw.get("year"))
    item["year"] = int(year_text) if re.fullmatch(r"\d{4}", year_text) else None
    item["price"] = quantity(raw.get("price") if raw.get("price") is not None else raw.get("price_raw"), "price")
    item["mileage"] = quantity(raw.get("mileage") if raw.get("mileage") is not None else raw.get("mileage_raw"), "mileage")
    item["fuel"] = categorical(raw.get("fuel"), {"hybrid": "hybrid", "dien": "electric", "electric": "electric",
                                             "diesel": "diesel", "dau": "diesel", "xang": "gasoline", "gasoline": "gasoline"}, contains=True)
    item["transmission"] = categorical(raw.get("transmission"), {
        "ban tu dong": "semi_automatic", "semi-automatic": "semi_automatic", "tu dong": "automatic", "so tu dong": "automatic",
        "automatic": "automatic", "at": "automatic", "so tay": "manual", "so san": "manual", "manual": "manual", "mt": "manual",
        "cvt": "cvt", "dct": "dct",
    }, contains=True)
    item["body_type"] = categorical(raw.get("body_type"), {"sedan": "sedan", "suv / cross over": "suv", "suv / crossover": "suv",
                                                          "suv": "suv", "hatchback": "hatchback", "pick-up (ban tai)": "pickup", "mpv": "mpv"})
    item["origin"] = categorical(raw.get("origin"), {"lap rap trong nuoc": "domestic", "nhap khau": "imported"})
    item["seller_type"] = categorical(raw.get("seller_type"), {"ca nhan": "individual", "salon": "dealer", "dealer": "dealer"})
    item["posted_at"] = posted_date(raw.get("posted_at"))
    item["url"] = normalize_url(raw.get("url"))
    item["image"] = normalize_url(raw.get("image"), item["url"]) if raw.get("image") else None
    item["crawl_time"] = raw.get("crawl_time") or datetime.now(timezone.utc).isoformat()
    item.update(vehicle_fields(raw, fuel=item["fuel"]))
    item["_description_audit"] = recover_description_fields(item, raw)
    return item
