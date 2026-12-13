"""Parse Oto.com.vn's server-rendered listings and vehicle detail pages."""

import re
from urllib.parse import urlsplit, urlunsplit

from car_crawler.core.response import ParseResult
from car_crawler.parsers.common import ParseError, html
from car_crawler.parsers.description import html_description
from car_crawler.pipelines.vehicle import trim_from_title
from car_crawler.utils.text import clean_text, fold
from car_crawler.utils.url import normalize_url


DETAIL_PATH = re.compile(r"/mua-ban-xe-[^/]+/[^/]+-aid(?:xc)?(\d+)/?$")


class OtoParser:
    def parse(self, response, scope):
        soup = html(response)
        match = DETAIL_PATH.fullmatch(urlsplit(response.url).path)
        if match:
            return ParseResult(items=[self.detail(soup, response, match[1])])

        urls = []
        cards = soup.select(".item-car")
        for card in cards:
            link = card.select_one("h3 a[href], .photo a[href]")
            url = normalize_url(link["href"], response.url) if link else None
            if url and DETAIL_PATH.fullmatch(urlsplit(url).path) and scope(url):
                urls.append(url)
        if not urls:
            text = fold(soup.get_text(" ", strip=True))
            last = soup.select_one("input#hddMaxPageIndex[value]")
            # Empty used-car searches can still display suggested new-car cards
            # (aidxm URLs), which are outside this crawler's used-car scope.
            explicit_empty = "co 0 tin ban xe" in text and last and last["value"] == "0"
            if soup.find("h1") and (explicit_empty or (not cards and any(marker in text for marker in (
                    "khong tim thay tin", "khong co tin rao", "co 0 tin ban xe")))):
                return ParseResult()
            raise ParseError("Oto.com.vn listing structure not recognized; inspect saved HTML")

        # The site's load-more code uses /pN and publishes the current/last page.
        # Queue only the next page, never every brand/location/filter combination.
        current = soup.select_one("input#hddPageIndex[value]")
        last = soup.select_one("input#hddMaxPageIndex[value]")
        parsed = urlsplit(response.url)
        page_match = re.search(r"/p([1-9]\d*)/?$", parsed.path)
        page = int(page_match[1]) if page_match else 1
        if (current and last and str(current["value"]).isdigit() and str(last["value"]).isdigit()
                and int(current["value"]) == page < int(last["value"])):
            path = re.sub(r"/p[1-9]\d*/?$", "", parsed.path).rstrip("/")
            next_url = urlunsplit((parsed.scheme, parsed.netloc, f"{path}/p{page + 1}", parsed.query, ""))
            if scope(next_url):
                urls.append(next_url)
        # Follow published brand partitions, then published models of that brand.
        # This also covers ads hidden by the broad list's repeated deep pages.
        if page == 1:
            for make in soup.select('li[makeid]'):
                brand_link = make.find('a', href=True, recursive=False)
                brand_url = normalize_url(brand_link['href'], response.url) if brand_link else None
                if parsed.path.rstrip('/') == '/mua-ban-xe':
                    if brand_url and scope(brand_url):
                        urls.append(brand_url)
                elif brand_url and urlsplit(brand_url).path.rstrip('/') == parsed.path.rstrip('/'):
                    for model in make.select('li[modelid] a[href]'):
                        model_url = normalize_url(model['href'], response.url)
                        if model_url and scope(model_url):
                            urls.append(model_url)
        return ParseResult(urls=list(dict.fromkeys(urls)))

    def detail(self, soup, response, identifier):
        heading = soup.select_one("h1.title-detail")
        rows = soup.select("ul.list-info li")
        if not heading or not rows:
            raise ParseError("Oto.com.vn detail structure not recognized")

        def hidden(key):
            node = soup.select_one(f'input[type="hidden"]#{key}[value]')
            return (clean_text(node["value"]) or None) if node else None

        if hidden("hddAutoId") not in (None, identifier):
            raise ParseError("Oto.com.vn listing ID differs from detail URL")
        fields = {}
        for row in rows:
            label = row.select_one("label.label")
            if label:
                label_text = clean_text(label.get_text(" ", strip=True))
                value = clean_text(row.get_text(" ", strip=True)).removeprefix(label_text).strip()
                fields[fold(label_text).rstrip(":")] = value

        crumbs = soup.select('.head-breadcrumb a[href]')

        def crumb(position):
            if len(crumbs) <= position:
                return None
            return re.sub(r"\s+(?:cũ|mới)$", "", clean_text(crumbs[position].get_text(" ", strip=True)), flags=re.I)

        title = clean_text(heading.get_text(" ", strip=True))
        brand, model = hidden("makeName") or crumb(1), crumb(2)
        year = fields.get("nam sx") or fields.get("nam san xuat") or hidden("hddYear")
        price = soup.select_one(".price-big .price")
        image = soup.select_one('meta[property="og:image"]')
        posted = soup.select_one(".date")
        # numberOfSeat is an explicit vehicle field, not the numeric door count
        # or the make/model IDs. Missing values remain unknown.
        seats = fields.get("so cho ngoi") or fields.get("so cho") or hidden("numberOfSeat")
        return {
            "source": "oto", "listing_id": identifier, "title": title,
            "brand": brand, "model": model, "year": year,
            # Use the displayed asking price; hidden finance prices can be stale.
            "price_raw": clean_text(price.get_text(" ", strip=True)) if price else None,
            "currency": "VND", "mileage_raw": fields.get("km da di"),
            "fuel": fields.get("nhien lieu"), "transmission": fields.get("hop so"),
            "body_type": fields.get("kieu dang"), "origin": fields.get("xuat xu"),
            "location": fields.get("tinh thanh"), "seller_type": None,
            "condition": fields.get("tinh trang") or hidden("secondHandName"),
            "seats": seats, "engine_capacity_l": fields.get("dung tich dong co") or fields.get("dung tich"),
            "trim": trim_from_title(title, brand, model, year),
            "posted_at": clean_text(posted.get_text(" ", strip=True)) if posted else None,
            "url": response.url, "image": image.get("content") if image else None,
            "crawl_time": response.fetched_at, "attributes_raw": fields,
            "description": html_description(soup, "oto"),
            "hidden_fields_raw": {key: hidden(key) for key in (
                "hddAutoId", "makeName", "hddYear", "numberOfSeat", "secondHandName")},
        }
