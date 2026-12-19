"""Review asking prices without guessing a replacement from a vehicle model.

The bounds below are review thresholds for this passenger-car dataset. They are
not asserted market limits. Raw evidence is always retained.
"""

from collections import Counter
import re

from car_crawler.utils.quantity import quantity
from car_crawler.utils.text import fold


MIN_REVIEW_PRICE = 10_000_000
MAX_REVIEW_PRICE = 100_000_000_000
PRICE_AUDIT_FIELDS = ("observation_id", "source", "listing_id", "action", "reported_price",
                      "price_raw", "evidence_price", "result_price", "reason", "evidence",
                      "source_file", "response_file")
NUMBER = r"\d+(?:[.,]\d+)*"
MONEY = rf"{NUMBER}\s*(?:ty|ti|trieu|tr|vnd|dong|d|₫)(?!\w)"
ASKING_PRICE = re.compile(
    rf"\b(?:gia(?:\s+(?:chao ban|chao|ban|xe))?|chot gia)\s*(?:[:=]|-(?=\s))?\s*"
    rf"(?P<amount>{MONEY}(?:\s+{MONEY}){{0,2}})(?!\w|[.,]\d)"
)
EXCLUDED_CONTEXT = re.compile(
    r"\b(?:tra truoc|dat coc|tien coc|tra gop|lai suat|phu kien|tien do|"
    r"sua chua|bao duong|mua moi|gia moi|lan banh|tiet kiem|bao hiem)\b"
)
NON_TOTAL_SUFFIX = re.compile(
    r"^\s*[(\[]?\s*(?:/\s*(?:\d+\s*)?(?:thang|ngay|gio|tuan|nam)|"
    r"(?:moi|mot|1|cho\s+\d+)\s*(?:thang|ngay|gio|tuan|nam)|"
    r"(?:[-–~/]|den|toi|hoac)\s*\d|tien (?:do|phu kien|sua|coc|tra gop)|"
    r"tra truoc|dat coc|tra gop|phi (?:dich vu|sang ten))\b"
)


def asking_price_claims(description):
    """Extract only explicit total asking-price statements, never bare numbers."""
    if not isinstance(description, str):
        return []
    text = fold(description)
    claims = []
    for match in ASKING_PRICE.finditer(text):
        prefix = re.split(r"[.!?;\n]", text[max(0, match.start() - 70):match.start()])[-1]
        suffix = text[match.end():match.end() + 70]
        if (EXCLUDED_CONTEXT.search(prefix) or NON_TOTAL_SUFFIX.search(suffix)
                or re.match(r"\s*(?:[-–~/]|den|toi|hoac)\s*\d", suffix)):
            continue
        if re.search(r"\b(?:khong|chua)\s*$", prefix):
            continue
        value = quantity(match["amount"], "price")
        if value is not None and value > 0:
            claims.append({"value": value, "excerpt": match.group(0)})
    return claims


def _positive_claim(pattern, text):
    for match in re.finditer(pattern, text):
        prefix = re.split(r"[.!?\n,;]", text[max(0, match.start() - 60):match.start()])[-1]
        if not re.search(r"\b(?:khong|chua)\b[^.!?\n,;]{0,35}$", prefix):
            return True
    return False


def assess_price(raw, price):
    """Return a price, review flags, an exclusion decision, and auditable events.

    Only an out-of-range value with one explicit total asking-price statement
    can be corrected automatically. Ordinary conflicts remain unchanged.
    """
    flags, events = [], []
    if price is None or price <= 0:
        return price, flags, False, events
    original = price
    outside = price < MIN_REVIEW_PRICE or price > MAX_REVIEW_PRICE
    claims = asking_price_claims(raw.get("description"))
    values = sorted({claim["value"] for claim in claims})
    evidence = " | ".join(dict.fromkeys(claim["excerpt"] for claim in claims))
    text = fold(str(raw.get("title") or "") + "\n" + str(raw.get("description") or ""))
    damaged = _positive_claim(r"\b(?:ban xac|xe hong|bo may|hong dong co|xe tai nan)\b", text)
    # Low advertised prices may be rent or fees, rather than a car asking price.
    non_sale = outside and _positive_claim(
        r"\b(?:cho thue xe|dich vu giay to|rut ho so goc|goc tim m[\W_]*u[\W_]*a|can tim mua)\b", text)
    if non_sale:
        flags.append("price_non_sale_listing")
    if len(values) > 1:
        flags.append("price_ambiguous_description")
    elif values and values[0] != price:
        if (outside and not non_sale and not damaged
                and MIN_REVIEW_PRICE <= values[0] <= MAX_REVIEW_PRICE):
            price = values[0]
            flags.append("price_corrected_from_description")
            outside = False
        else:
            flags.append("price_conflict_description")
    if outside:
        flags.append("price_out_of_range_low" if price < MIN_REVIEW_PRICE else "price_out_of_range_high")
        if damaged and price < MIN_REVIEW_PRICE:
            flags.append("price_damaged_vehicle")
    blocked = non_sale or (outside and not (damaged and price < MIN_REVIEW_PRICE))
    if flags:
        events.append({"action": "corrected" if price != original else "review",
                       "reported_price": original, "price_raw": raw.get("price_raw"),
                       "evidence_price": values[0] if len(values) == 1 else None,
                       "result_price": price, "reason": "|".join(flags), "evidence": evidence})
    return price, flags, blocked, events


def price_summary(rows):
    counts = Counter(flag for row in rows for flag in row.get("quality_flags", [])
                     if flag.startswith("price_"))
    return {"flags": dict(sorted(counts.items())), "review_bounds_vnd":
            {"min": MIN_REVIEW_PRICE, "max": MAX_REVIEW_PRICE}}
