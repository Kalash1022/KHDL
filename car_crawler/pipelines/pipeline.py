import logging

from car_crawler.pipelines.normalizer import normalize_item
from car_crawler.pipelines.validator import validate_item


class Pipeline:
    def process(self, items, source, scope=None):
        accepted, rejected = [], []
        logger = logging.getLogger("car_crawler")
        for original in items:
            if not isinstance(original, dict):
                rejected.append(({"value": str(original)}, ["Parser item must be a dictionary"]))
                continue
            raw = dict(original)
            raw["source"] = source
            try:
                normalized = normalize_item(raw)
                errors = validate_item(normalized, raw)
                if scope and normalized.get("url") and not scope(normalized["url"]):
                    errors.append("Listing URL outside spider scope")
            except (ValueError, TypeError, OverflowError) as exc:
                errors = [f"Normalization error: {exc}"]
                normalized = None
            if errors:
                rejected.append((raw, errors))
                logger.warning("ITEM INVALID id=%s errors=%s", raw.get("listing_id"), "; ".join(errors))
            else:
                accepted.append((raw, normalized))
        return accepted, rejected
