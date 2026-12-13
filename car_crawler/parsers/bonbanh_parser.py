import re
from urllib.parse import urlsplit

from car_crawler.core.response import ParseResult
from car_crawler.core.retry import RetryHint
from car_crawler.parsers.common import ParseError, html, pagination
from car_crawler.parsers.description import html_description
from car_crawler.pipelines.vehicle import trim_from_title
from car_crawler.utils.text import clean_text, fold
from car_crawler.utils.url import normalize_url


def seller_type(soup, base_url):
    # Salon profiles are also hosted on <salon>.bonbanh.com, as seen in saved HTML.
    for link in soup.select('.contact-box a[href]'):
        target = normalize_url(link["href"], base_url)
        if not target:
            continue
        parsed = urlsplit(target)
        if parsed.hostname in ("bonbanh.com", "www.bonbanh.com"):
            if re.search(r"(?:^|/)salon(?:[-/]|$)", parsed.path):
                return "dealer"
        elif parsed.hostname and parsed.hostname.endswith(".bonbanh.com"):
            return "dealer"
    return None


class BonBanhParser:
    def retry_response(self, response):
        if response.status != 200 or len(response.body) > 20000:
            return None
        soup = html(response)
        notice = soup.find(id="tb")
        if not notice or soup.select_one(".car-item, .box_car_detail"):
            return None
        if "may chu dang qua tai" not in fold(notice.get_text(" ", strip=True)):
            return None
        wait = 30.0
        refresh = soup.find("meta", attrs={"http-equiv": re.compile(r"^refresh$", re.I)})
        if refresh:
            seconds = str(refresh.get("content", "")).split(";", 1)[0].strip()
            if re.fullmatch(r"\d+(?:\.\d+)?", seconds):
                wait = max(wait, float(seconds))
        return RetryHint("Bonbanh reports server overload (HTTP 200)", wait)

    def parse(self, response, scope):
        soup = html(response)
        if re.search(r"/xe-[^/]+-\d+/?$", urlsplit(response.url).path):
            return ParseResult(items=[self.detail(soup, response)])
        base_url = response.url
        base = soup.select_one("base[href]")
        if base:
            candidate = normalize_url(base["href"], response.url)
            if candidate and urlsplit(candidate).netloc == urlsplit(response.url).netloc:
                base_url = candidate
        urls = []
        for card in soup.select(".car-item"):
            link = card.select_one("a[href]")
            if link:
                url = normalize_url(link["href"], base_url)
                if url and scope(url):
                    urls.append(url)
        urls.extend(pagination(soup, base_url, scope))
        if not urls and not any(marker in fold(soup.get_text(" ", strip=True)) for marker in ("khong tim thay", "khong co tin")):
            raise ParseError("Bonbanh listing structure not recognized; inspect saved HTML")
        return ParseResult(urls=list(dict.fromkeys(urls)))

    def detail(self, soup, response):
        heading = soup.find("h1")
        if not heading or not soup.select_one(".box_car_detail"):
            raise ParseError("Bonbanh detail structure not recognized")
        fields = {}
        for row in soup.select(".box_car_detail .row, .box_car_detail .row_last"):
            label, value = row.select_one(".label"), row.select_one(".inp")
            if label and value:
                fields[fold(label.get_text(" ", strip=True)).rstrip(":")] = clean_text(value.get_text(" ", strip=True))
        crumbs = {}
        for node in soup.select('.breadcrum [itemprop="itemListElement"]'):
            position, value = node.select_one('[itemprop="position"]'), node.select_one('[itemprop="name"]')
            if position and value:
                crumbs[position.get("content")] = clean_text(value.get_text(" ", strip=True))
        heading_text = clean_text(heading.get_text(" ", strip=True))
        title, separator, price = heading_text.rpartition(" - ")
        posted = re.search(r"Đăng ngày\s+(\d{1,2}/\d{1,2}/\d{4})", clean_text(soup.get_text(" ", strip=True)))
        location = None
        for link in soup.select(".short_link a"):
            match = re.search(r"\sở\s+(.+)$", clean_text(link.get_text(" ", strip=True)))
            if match:
                location = match.group(1)
                break
        image = soup.select_one('meta[property="og:image"]')
        identifier = re.search(r"-(\d+)/?$", urlsplit(response.url).path).group(1)
        return {
            "source": "bonbanh", "listing_id": identifier,
            "title": title if separator else heading_text,
            "brand": crumbs.get("3"), "model": crumbs.get("4"),
            "year": fields.get("nam san xuat"), "price_raw": price if separator else None,
            "mileage_raw": fields.get("so km da di"), "fuel": fields.get("dong co"),
            "transmission": fields.get("hop so"), "body_type": fields.get("kieu dang"),
            "origin": fields.get("xuat xu"), "location": location,
            "seller_type": seller_type(soup, response.url),
            "condition": fields.get("tinh trang"), "seats": fields.get("so cho ngoi"),
            "engine_capacity_l": fields.get("dong co"),
            "trim": trim_from_title(title if separator else heading_text, crumbs.get("3"), crumbs.get("4"), fields.get("nam san xuat")),
            "posted_at": posted.group(1) if posted else None, "url": response.url,
            "image": image.get("content") if image else None, "crawl_time": response.fetched_at,
            "attributes_raw": fields,
            "description": html_description(soup, "bonbanh"),
        }
