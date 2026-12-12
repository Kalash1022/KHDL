from abc import ABC, abstractmethod
import re
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit
from car_crawler.utils.url import normalize_url


class BaseSpider(ABC):
    name = ""
    start_urls = ()
    allowed_hosts = ()

    def __init__(self, start_urls=None):
        if start_urls:
            urls = [normalize_url(url) for url in start_urls]
            if not all(urls):
                raise ValueError("Invalid start URL")
            self.start_urls = tuple(urls)
        if not self.start_urls:
            raise ValueError("At least one start URL is required")
        for url in self.start_urls:
            if not self.allowed(url):
                raise ValueError(f"Start URL outside spider scope: {url}")

    def allowed(self, url):
        return bool(normalize_url(url)) and urlsplit(url).netloc in self.allowed_hosts

    def retry_response(self, response):
        """Return RetryHint for a known temporary notice, otherwise None."""
        return None

    def prepare_resume(self, checkpoint, run_id, previous_settings, settings):
        """Restore a source's traversal frontier when its limits change."""
        if any(previous_settings.get(name) is not None and getattr(settings, name) is None
               for name in ("max_depth", "max_urls")):
            return checkpoint.requeue_done(run_id, lambda url: self.listing_id(url) is None)
        return 0

    def listing_id(self, url):
        """Stable public ad ID; aliases must not cause another detail request."""
        patterns = {
            "bonbanh": r"/xe-[^/]+-(\d+)/?$",
            "chotot": r"/(\d+)\.html?/?$",
            "oto": r"-aid(?:xc)?(\d+)/?$",
        }
        match = re.search(patterns[self.name], urlsplit(url).path) if self.name in patterns else None
        return match[1] if match else None

    def request_key(self, url):
        identifier = self.listing_id(url)
        return "ad:" + identifier if identifier else url

    def listing_family(self, url):
        parts = urlsplit(url)
        path = re.sub(r"/(?:p\d+|page,\d+)/?$", "", parts.path).rstrip("/")
        query = urlencode([(k, v) for k, v in parse_qsl(parts.query) if k != "page"])
        return urlunsplit((parts.scheme, parts.netloc, path, query, ""))

    @abstractmethod
    def parse(self, response):
        """Return ParseResult(items, urls); never perform HTTP or file writes."""
