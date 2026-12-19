from datetime import datetime, timezone

from car_crawler.utils.url import normalize_url


def validate_item(item, raw=None, *, reference_year=None):
    errors = []
    for key in ("source", "listing_id", "url"):
        if not item.get(key):
            errors.append(f"{key} is required")
    if item.get("url") and not normalize_url(item["url"]):
        errors.append("url must be HTTP/HTTPS")
    if item.get("price") is None or item["price"] <= 0:
        errors.append("price must be > 0 VND")
    if item.get("_price_requires_review"):
        errors.append("asking price requires source verification")
    reference_year = reference_year if reference_year is not None else datetime.now(timezone.utc).year
    if item.get("year") is None or not 1886 <= item["year"] <= reference_year + 1:
        errors.append("year is missing or outside valid range")
    if item.get("mileage") is not None and item["mileage"] < 0:
        errors.append("mileage must be >= 0")
    if raw:
        if raw.get("mileage_unit") and str(raw["mileage_unit"]).lower() not in ("kmt", "km", "kilometer", "kilometre", "kilometers", "kilometres"):
            errors.append("non-kilometre odometer requires explicit conversion")
        if raw.get("price_flagged"):
            errors.append("source flags this price as invalid")
        if raw.get("currency") and str(raw["currency"]).upper() != "VND":
            errors.append("non-VND price requires explicit currency conversion")
        supplied_mileage = raw.get("mileage") if raw.get("mileage") is not None else raw.get("mileage_raw")
        if supplied_mileage not in (None, "") and item.get("mileage") is None:
            errors.append("mileage could not be parsed")
    return errors
