"""Read only the seller's description, never page-wide menus or related ads."""

import json
import re

from car_crawler.parsers.common import html
from car_crawler.utils.text import clean_text


def html_description(soup, source):
    selector = {"bonbanh": ".car_des .des_txt", "oto": ".description"}.get(source)
    node = soup.select_one(selector) if selector else None
    return clean_text(node.get_text(" ", strip=True)) if node else None


def response_description(response, source, listing_id):
    if source != "chotot":
        pattern = r"-aid(?:xc)?(\d+)/?$" if source == "oto" else r"-(\d+)/?$"
        identifier = re.search(pattern, response.url)
        if not identifier or identifier[1] != str(listing_id):
            return None
        soup = html(response)
        hidden = soup.select_one('input#hddAutoId[value]') if source == "oto" else None
        if hidden and str(hidden["value"]) != str(listing_id):
            return None
        return html_description(soup, source)
    if "json" in str(response.headers).lower() or response.text.lstrip().startswith("{"):
        data = response.json()
    else:
        node = html(response).find("script", id="__NEXT_DATA__")
        if not node:
            return None
        data = json.loads(node.get_text()).get("props", {}).get("initialState", {}).get("adView", {}).get("adInfo", {})
    ad = data.get("ad") if isinstance(data, dict) else None
    if not isinstance(ad, dict) or str(ad.get("list_id") or ad.get("listing_id")) != str(listing_id):
        return None
    return clean_text(ad.get("body")) if isinstance(ad.get("body"), str) else None
