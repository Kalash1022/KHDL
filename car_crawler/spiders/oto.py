import re
from urllib.parse import urlsplit

from car_crawler.parsers.oto_parser import DETAIL_PATH, OtoParser
from car_crawler.spiders.base_spider import BaseSpider


class OtoSpider(BaseSpider):
    name = "oto"
    start_urls = ("https://oto.com.vn/mua-ban-xe",)
    allowed_hosts = ("oto.com.vn", "www.oto.com.vn")

    def prepare_resume(self, checkpoint, run_id, previous_settings, settings):
        expanded = any(previous_settings.get(name) is not None and getattr(settings, name) is None
                       for name in ("max_depth", "max_urls"))
        if not expanded:
            # Revisit the root to discover public brand/model partitions added
            # after the original broad-list crawl, without refetching saved ads.
            return checkpoint.requeue_done(run_id, lambda url: urlsplit(url).path.rstrip("/") == "/mua-ban-xe")
        # Older runs could mark a listing done while dropping its deeper links.
        # Revisit listings to rediscover them; completed car details stay saved.
        return checkpoint.requeue_done(run_id, lambda url: self.allowed(url)
                                       and not DETAIL_PATH.fullmatch(urlsplit(url).path))

    def allowed(self, url):
        path = urlsplit(url).path
        return super().allowed(url) and bool(
            re.fullmatch(r"/mua-ban-xe(?:-[^/]+)?(?:/p[1-9]\d*)?/?", path)
            or DETAIL_PATH.fullmatch(path)
        )

    def parse(self, response):
        return OtoParser().parse(response, self.allowed)
