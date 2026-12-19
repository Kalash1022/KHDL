"""Parse the explicit units used in Vietnamese listing quantities."""

from decimal import Decimal, InvalidOperation
import re

from car_crawler.utils.text import fold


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
