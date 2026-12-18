from urllib.parse import urlsplit
from car_crawler.parsers.other_parser import JsonLdParser
from car_crawler.spiders.base_spider import BaseSpider


class JsonLdSpider(BaseSpider):
    name = "jsonld"

    def __init__(self, start_urls=None):
        if not start_urls:
            raise ValueError("jsonld requires --start-url")
        from car_crawler.utils.url import normalize_url
        normalized = [normalize_url(url) for url in start_urls]
        if not all(normalized):
            raise ValueError("Invalid start URL")
        self.allowed_hosts = tuple({urlsplit(url).netloc for url in normalized})
        super().__init__(normalized)

    def parse(self, response):
        return JsonLdParser().parse(response, self.allowed)
