from datetime import datetime, timezone
import logging
import time
from urllib.parse import urlsplit
from urllib.robotparser import RobotFileParser

import requests

from car_crawler.core.rate_limiter import RateLimiter
from car_crawler.core.response import Response
from car_crawler.core.retry import RETRY_STATUSES, retry_delay
from car_crawler.utils.url import normalize_url, origin


class DownloadError(Exception):
    pass


class RobotsDenied(DownloadError):
    pass


class AccessBlocked(DownloadError):
    pass


class TemporaryUnavailable(DownloadError):
    def __init__(self, message, response):
        super().__init__(message)
        self.response = response


class Downloader:
    def __init__(self, settings, allowed_hosts, session=None, sleep=time.sleep):
        self.settings = settings
        self.allowed_hosts = set(allowed_hosts)
        self.session = session or requests.Session()
        self.session.headers.update({"User-Agent": settings.user_agent, "Accept": "text/html,application/json;q=0.9,*/*;q=0.5"})
        self.limiter = RateLimiter(settings.delay)
        self.sleep = sleep
        self.robots = {}
        self.logger = logging.getLogger("car_crawler")

    def close(self):
        self.session.close()

    def _in_scope(self, url):
        return urlsplit(url).netloc in self.allowed_hosts

    def _request(self, url, retry_response=None):
        for attempt in range(self.settings.retries + 1):
            self.limiter.wait(url)
            self.logger.info("REQUEST %s", url)
            try:
                with self.session.get(url, timeout=self.settings.timeout, allow_redirects=False, stream=True) as result:
                    headers = dict(result.headers)
                    if result.status_code in RETRY_STATUSES and attempt < self.settings.retries:
                        wait = retry_delay(attempt, self.settings.backoff, result.headers.get("Retry-After"))
                        self.logger.warning("RETRY %s status=%s attempt=%s/%s wait=%.2fs", url, result.status_code, attempt + 1, self.settings.retries, wait)
                        # Close the response before sleeping to release its connection.
                        result.close()
                        self.sleep(wait)
                        continue
                    body = bytearray()
                    for chunk in result.iter_content(chunk_size=65536):
                        body.extend(chunk)
                        if len(body) > self.settings.max_bytes:
                            raise DownloadError("Response exceeds max_bytes")
                    encoding = result.encoding
                    if not encoding or ("charset=" not in result.headers.get("Content-Type", "").lower()):
                        encoding = "utf-8"
                    response = Response(url, result.status_code, headers, bytes(body), encoding,
                                        fetched_at=datetime.now(timezone.utc).isoformat())
                    self.logger.info("RESPONSE %s status=%s bytes=%s", url, response.status, len(body))
                    hint = retry_response(response) if retry_response and response.status == 200 else None
                    if hint:
                        if attempt >= self.settings.retries:
                            raise TemporaryUnavailable(f"{hint.reason}; exhausted {self.settings.retries} retries", response)
                        wait = max(hint.wait, retry_delay(attempt, self.settings.backoff, result.headers.get("Retry-After")))
                        self.logger.warning("RETRY %s reason=%s attempt=%s/%s wait=%.2fs", url, hint.reason, attempt + 1, self.settings.retries, wait)
                        result.close()
                        self.sleep(wait)
                        continue
                    return response
            except requests.RequestException as exc:
                if attempt >= self.settings.retries:
                    raise DownloadError(str(exc)) from exc
                wait = retry_delay(attempt, self.settings.backoff)
                self.logger.warning("RETRY %s network attempt=%s/%s wait=%.2fs", url, attempt + 1, self.settings.retries, wait)
                self.sleep(wait)
        raise DownloadError("Retry exhausted")

    def _allowed(self, url):
        root = origin(url)
        if root not in self.robots:
            current = root + "/robots.txt"
            response = None
            for _ in range(6):
                response = self._request(current)
                if response.status not in (301, 302, 303, 307, 308):
                    break
                location = next((v for k, v in response.headers.items() if k.lower() == "location"), "")
                if not location:
                    raise RobotsDenied("robots.txt redirect has no Location header")
                target = normalize_url(location, current)
                if not target or not self._in_scope(target):
                    raise RobotsDenied("robots.txt redirects outside allowed hosts")
                current = target
            else:
                raise RobotsDenied("robots.txt redirect limit exceeded")
            if response.status in (404, 410):
                self.robots[root] = True
            elif response.status in (401, 403, 429):
                raise AccessBlocked(f"robots.txt access blocked: HTTP {response.status}")
            elif response.status != 200:
                raise RobotsDenied(f"robots.txt unavailable: HTTP {response.status}")
            else:
                content_type = next((v for k, v in response.headers.items() if k.lower() == "content-type"), "")
                if "html" in content_type.lower() or "<html" in response.text[:1000].lower():
                    raise RobotsDenied("robots.txt returned HTML; refusing to assume permission")
                parser = RobotFileParser(root + "/robots.txt")
                parser.parse(response.text.splitlines())
                self.robots[root] = parser
                delay = parser.crawl_delay(self.settings.user_agent) or 0
                rate = parser.request_rate(self.settings.user_agent)
                if rate and rate.requests > 0:
                    delay = max(delay, rate.seconds / rate.requests)
                self.limiter.set_delay(url, delay)
        rule = self.robots[root]
        return rule if isinstance(rule, bool) else rule.can_fetch(self.settings.user_agent, url)

    def get(self, url, retry_response=None):
        requested = url
        for _ in range(6):
            if not self._in_scope(url):
                raise DownloadError("URL or redirect outside allowed hosts")
            if not self._allowed(url):
                raise RobotsDenied(f"robots.txt disallows {url}")
            response = self._request(url, retry_response)
            if response.status not in (301, 302, 303, 307, 308):
                response.request_url = requested
                return response
            location = next((v for k, v in response.headers.items() if k.lower() == "location"), "")
            if not location:
                raise DownloadError("Redirect has no Location header")
            target = normalize_url(location, url)
            if not target:
                raise DownloadError("Invalid redirect URL")
            url = target
        raise DownloadError("Redirect limit exceeded")
