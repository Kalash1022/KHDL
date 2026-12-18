import re
from urllib.parse import urlsplit
from car_crawler.parsers.chotot_parser import ChoTotParser
from car_crawler.spiders.base_spider import BaseSpider


class ChoTotSpider(BaseSpider):
    name = "chotot"
    start_urls = ("https://xe.chotot.com/mua-ban-oto",)
    allowed_hosts = ("xe.chotot.com",)

    def allowed(self, url):
        path = urlsplit(url).path
        return super().allowed(url) and bool(re.fullmatch(r"/mua-ban-oto(?:-[^/]+)?(?:/\d+\.html?)?/?", path))

    def parse(self, response):
        return ChoTotParser().parse(response, self.allowed)
