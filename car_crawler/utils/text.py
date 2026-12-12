import re
import unicodedata


def clean_text(value):
    return re.sub(r"\s+", " ", str(value)).strip() if value is not None else ""


def fold(value):
    text = unicodedata.normalize("NFKD", clean_text(value).lower().replace("đ", "d"))
    return "".join(c for c in text if not unicodedata.combining(c))
