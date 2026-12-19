from datetime import datetime, timezone
import re

from car_crawler.utils.text import clean_text, fold
from car_crawler.utils.url import normalize_url
from car_crawler.pipelines.vehicle import vehicle_fields
from car_crawler.pipelines.description import recover_description_fields
from car_crawler.pipelines.price import assess_price
from car_crawler.utils.quantity import decimal_number, quantity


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
        "ban tu dong": "semi_automatic", "semi-automatic": "semi_automatic", "cvt": "cvt", "dct": "dct", "tu dong": "automatic", "so tu dong": "automatic",
        "automatic": "automatic", "at": "automatic", "so tay": "manual", "so san": "manual", "manual": "manual", "mt": "manual",
        "cvt": "cvt", "dct": "dct",
    }, contains=True)
    item["body_type"] = categorical(raw.get("body_type"), {"sedan": "sedan", "suv / cross over": "suv", "suv / crossover": "suv",
                                                          "suv": "suv", "hatchback": "hatchback", "pick-up (ban tai)": "pickup", "ban tai / pickup": "pickup", "ban tai": "pickup", "pickup": "pickup", "minivan (mpv)": "mpv", "mpv": "mpv"})
    item["origin"] = categorical(raw.get("origin"), {"lap rap trong nuoc": "domestic", "nhap khau": "imported"})
    item["seller_type"] = categorical(raw.get("seller_type"), {"ca nhan": "individual", "salon": "dealer", "dealer": "dealer"})
    item["posted_at"] = posted_date(raw.get("posted_at"))
    item["url"] = normalize_url(raw.get("url"))
    item["image"] = normalize_url(raw.get("image"), item["url"]) if raw.get("image") else None
    item["crawl_time"] = raw.get("crawl_time") or datetime.now(timezone.utc).isoformat()
    item.update(vehicle_fields(raw, fuel=item["fuel"]))
    item["_description_audit"] = recover_description_fields(item, raw)
    item["price"], item["_price_flags"], item["_price_requires_review"], item["_price_audit"] = assess_price(raw, item["price"])
    return item
