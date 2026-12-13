import json
import re
from urllib.parse import urlsplit

from bs4 import BeautifulSoup

from car_crawler.utils.text import clean_text
from car_crawler.utils.url import normalize_url


class ParseError(Exception):
    pass


def html(response):
    return BeautifulSoup(response.body, "html.parser", from_encoding=response.encoding)


def structured_data(soup):
    for node in soup.find_all("script", type="application/ld+json"):
        try:
            value = json.loads(node.get_text())
        except (TypeError, ValueError):
            continue
        stack = value[:] if isinstance(value, list) else [value]
        while stack:
            item = stack.pop(0)
            if isinstance(item, dict):
                yield item
                graph = item.get("@graph", [])
                if isinstance(graph, list):
                    stack.extend(graph)


def name(value):
    if isinstance(value, dict):
        return value.get("name") or value.get("value")
    return value


def jsonld_item(node, response, source):
    types = node.get("@type", [])
    types = [types] if isinstance(types, str) else types
    if not any(t in ("Car", "Vehicle", "Product") for t in types):
        return None
    offers = node.get("offers", {})
    if isinstance(offers, list):
        offers = offers[0] if offers else {}
    if not isinstance(offers, dict):
        offers = {}
    currency = offers.get("priceCurrency", "VND")
    url = normalize_url(node.get("url") or response.url, response.url)
    identifier = node.get("productID") or node.get("sku") or node.get("identifier")
    if isinstance(identifier, dict):
        identifier = identifier.get("value")
    if not identifier and url:
        match = re.search(r"(\d+)(?:\.html?)?/?$", urlsplit(url).path)
        identifier = match.group(1) if match else None
    image = node.get("image")
    if isinstance(image, list):
        image = image[0] if image else None
    if isinstance(image, dict):
        image = image.get("url") or image.get("contentUrl")
    odometer = node.get("mileageFromOdometer")
    return {
        "source": source, "listing_id": identifier, "title": node.get("name"),
        "brand": name(node.get("brand")), "model": name(node.get("model")),
        "year": node.get("vehicleModelDate") or node.get("productionDate"),
        "price_raw": offers.get("price"), "currency": currency,
        "mileage_raw": name(odometer),
        "mileage_unit": (odometer.get("unitCode") or odometer.get("unitText")) if isinstance(odometer, dict) else None,
        "fuel": node.get("fuelType"), "transmission": node.get("vehicleTransmission"),
        "body_type": node.get("bodyType"), "origin": name(node.get("countryOfOrigin")),
        "location": name(offers.get("availableAtOrFrom")),
        "seller_type": None, "posted_at": node.get("datePosted"),
        "url": url, "image": normalize_url(image, response.url) if image else None,
        "crawl_time": response.fetched_at,
        "description": node.get("description") if isinstance(node.get("description"), str) else None,
    }


def pagination(soup, base, scope):
    links = []
    for node in soup.select('a[href], .navpage [url]'):
        href = node.get("href") or node.get("url")
        url = normalize_url(href, base)
        if not url or not scope(url):
            continue
        # Follow explicit pagination, not every category/filter combination.
        if re.search(r"/page,\d+", urlsplit(url).path) or re.search(r"(?:^|&)page=\d+(?:&|$)", urlsplit(url).query):
            links.append(url)
    return list(dict.fromkeys(links))
