import json
import re
from urllib.parse import urlsplit

from car_crawler.core.response import ParseResult
from car_crawler.parsers.common import ParseError, html, jsonld_item, pagination, structured_data
from car_crawler.utils.url import normalize_url


def parameter_values(value):
    if isinstance(value, dict):
        value = list(value.values())
    if not isinstance(value, list):
        return {}
    return {entry["id"]: entry.get("value") for entry in value if isinstance(entry, dict) and "id" in entry}


class ChoTotParser:
    def item(self, ad, response, parameters=None, url=None):
        params = parameter_values(ad.get("params"))
        params.update(parameter_values(parameters))
        identifier = ad.get("list_id") or ad.get("listing_id")
        # Older 'mileage' is a range code; never treat it as kilometres.
        mileage = params.get("mileage_v2", ad.get("mileage_v2"))
        if mileage is None and params.get("condition_ad") == "Mới":
            mileage = 0
        return {
            "source": "chotot", "listing_id": identifier, "title": ad.get("subject"),
            "brand": params.get("carbrand") or ad.get("carbrand_name"),
            "model": params.get("carmodel") or ad.get("carmodel_name"),
            "year": params.get("mfdate", ad.get("mfdate")),
            "price_raw": ad.get("price_string") or ad.get("price"),
            "price": ad.get("price"), "mileage_raw": mileage,
            "fuel": params.get("fuel"), "transmission": params.get("gearbox"),
            "body_type": params.get("cartype"), "origin": params.get("carorigin"),
            "condition": params.get("condition_ad"),
            # params contain decoded display values; ad.carseats may be a category code.
            "seats": params.get("carseats"),
            "location": params.get("region") or ad.get("region_name"),
            "seller_type": "dealer" if ad.get("company_ad") is True else "individual" if ad.get("company_ad") is False else None,
            "posted_at": ad.get("list_time") or ad.get("date"),
            "url": url or ad.get("url") or response.url,
            "image": ad.get("image") or ad.get("thumbnail_image"),
            "crawl_time": response.fetched_at,
            "price_flagged": ad.get("is_price_not_valid", False),
            "attributes_raw": params,
            "description": ad.get("body") if isinstance(ad.get("body"), str) else None,
        }

    def parse(self, response, scope):
        content_type = next((v for k, v in response.headers.items() if k.lower() == "content-type"), "")
        if "json" in content_type:
            data = response.json()
            if not isinstance(data, dict):
                raise ParseError("Chotot JSON must be an object")
            if isinstance(data.get("ads"), list):
                items = []
                for ad in data["ads"]:
                    identifier = ad.get("list_id")
                    url = ad.get("url") or f"https://xe.chotot.com/mua-ban-oto/{identifier}.htm"
                    items.append(self.item(ad, response, url=url))
                return ParseResult(items=items, urls=[data["next_url"]] if data.get("next_url") else [])
            if isinstance(data.get("ad"), dict):
                return ParseResult(items=[self.item(data["ad"], response, data.get("ad_params") or data.get("parameters"))])
            raise ParseError("Chotot JSON structure not recognized")
        soup = html(response)
        node = soup.find("script", id="__NEXT_DATA__")
        state = {}
        if node:
            try:
                root = json.loads(node.get_text())
                state = root.get("props", {}).get("initialState", {})
            except (ValueError, AttributeError) as exc:
                raise ParseError("Invalid Chotot embedded JSON") from exc
        is_detail = bool(re.search(r"/\d+\.htm[l]?/?$", urlsplit(response.url).path))
        if is_detail:
            info = state.get("adView", {}).get("adInfo", {})
            if info and isinstance(info.get("ad"), dict):
                return ParseResult(items=[self.item(info["ad"], response, info.get("ad_params") or info.get("parameters"))])
            for value in structured_data(soup):
                item = jsonld_item(value, response, "chotot")
                if item:
                    return ParseResult(items=[item])
            raise ParseError("Chotot detail structure not recognized")
        urls = []
        # Detail links carry canonical public listing IDs, including promoted ads.
        for link in soup.select('a[href]'):
            url = normalize_url(link["href"], response.url)
            if url and scope(url) and re.search(r"/\d+\.htm[l]?/?$", urlsplit(url).path):
                urls.append(url)
        for value in structured_data(soup):
            if value.get("@type") == "ItemList":
                for entry in value.get("itemListElement", []):
                    url = normalize_url(entry.get("url", ""), response.url)
                    if url and scope(url) and re.search(r"/\d+\.htm[l]?/?$", urlsplit(url).path):
                        urls.append(url)
        urls.extend(pagination(soup, response.url, scope))
        if not urls and state.get("adlisting", {}).get("data", {}).get("ads") != []:
            raise ParseError("Chotot listing structure not recognized; inspect saved HTML")
        urls.extend(self.public_price_partitions(soup, response.url, scope))
        return ParseResult(urls=list(dict.fromkeys(urls)))

    @staticmethod
    def public_price_partitions(soup, base_url, scope):
        # The public headline can exceed adlisting.data.total's 10,000 cap.
        # Follow the site's ten explicit price bands, without multiplying every
        # brand, location, seat, fuel and gearbox combination.
        if urlsplit(base_url).path.rstrip('/') != '/mua-ban-oto' or urlsplit(base_url).query:
            return []
        urls = []
        for link in soup.select('a[href]'):
            url = normalize_url(link['href'], base_url)
            if (url and scope(url) and not urlsplit(url).query
                    and re.fullmatch(r'/mua-ban-oto-gia-[^/]+-sdpr(?:[1-9]|10)/?', urlsplit(url).path)):
                urls.append(url)
        return list(dict.fromkeys(urls))
