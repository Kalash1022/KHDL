import re
from urllib.parse import urlsplit
from car_crawler.parsers.bonbanh_parser import BonBanhParser
from car_crawler.spiders.base_spider import BaseSpider


class BonBanhSpider(BaseSpider):
    name = "bonbanh"
    start_urls = ("https://bonbanh.com/oto",)
    allowed_hosts = ("bonbanh.com", "www.bonbanh.com")

    def allowed(self, url):
        path = urlsplit(url).path
        return super().allowed(url) and (path == "/oto" or path.startswith("/oto/") or bool(re.fullmatch(r"/xe-[^/]+-\d+/?", path)))

    def parse(self, response):
        return BonBanhParser().parse(response, self.allowed)

    def retry_response(self, response):
        return BonBanhParser().retry_response(response)
