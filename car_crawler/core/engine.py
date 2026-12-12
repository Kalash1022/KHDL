import hashlib
import json
import logging
import os
from pathlib import Path

from car_crawler.core.downloader import AccessBlocked, DownloadError, RobotsDenied, TemporaryUnavailable
from car_crawler.core.scheduler import Scheduler
from car_crawler.parsers.common import ParseError
from car_crawler.pipelines.csv_writer import export_snapshot
from car_crawler.pipelines.pipeline import Pipeline


class Engine:
    def __init__(self, spider, downloader, checkpoint, run_id, settings, data_dir, stop_event=None):
        self.spider = spider
        self.downloader = downloader
        self.checkpoint = checkpoint
        self.run_id = run_id
        self.settings = settings
        self.data_dir = Path(data_dir)
        self.scheduler = Scheduler(checkpoint, run_id, spider, settings)
        self.pipeline = Pipeline()
        self.logger = logging.getLogger("car_crawler")
        self.stop_event = stop_event

    def save_response(self, response, url):
        folder = self.data_dir / "raw" / "responses" / self.spider.name / self.run_id
        folder.mkdir(parents=True, exist_ok=True)
        digest = hashlib.sha256(url.encode()).hexdigest()
        suffix = ".json" if "json" in str(response.headers).lower() else ".html"
        body_path = folder / (digest + suffix)
        # An interrupted write is replaceable when its inflight URL is retried.
        temporary = body_path.with_suffix(body_path.suffix + ".tmp")
        temporary.write_bytes(response.body)
        os.replace(temporary, body_path)
        metadata = {"url": response.url, "request_url": url, "status": response.status,
                    "encoding": response.encoding, "fetched_at": response.fetched_at,
                    "content_type": next((v for k, v in response.headers.items() if k.lower() == "content-type"), "")}
        body_path.with_suffix(".meta.json").write_text(json.dumps(metadata, ensure_ascii=False, indent=2), encoding="utf-8")

    def run(self):
        self.checkpoint.recover(self.run_id)
        self.scheduler.add(self.spider.start_urls)
        self.logger.info("START CRAWLER source=%s snapshot=%s", self.spider.name, self.run_id)
        processed = 0
        outcome = "paused"
        try:
            while self.settings.max_pages is None or processed < self.settings.max_pages:
                if self.stop_event is not None and self.stop_event.is_set():
                    outcome = "interrupted"
                    self.logger.info("Stop requested; saved progress can be resumed")
                    break
                request = self.scheduler.next()
                if request is None:
                    outcome = "complete"
                    break
                url, depth = request
                processed += 1
                try:
                    response = self.downloader.get(url, retry_response=self.spider.retry_response)
                    self.save_response(response, url)
                    if response.status in (401, 403, 429):
                        raise AccessBlocked(f"HTTP {response.status}; stopped this source")
                    if response.status < 200 or response.status >= 300:
                        raise DownloadError(f"HTTP {response.status}")
                    if not self.spider.allowed(response.url):
                        raise DownloadError("Final response URL outside spider scope")
                    content_type = next((v for k, v in response.headers.items() if k.lower() == "content-type"), "").lower()
                    if content_type and not any(t in content_type for t in ("html", "json", "xml")):
                        raise DownloadError(f"Unsupported content type: {content_type}")
                    title_text = response.text[:4000].lower()
                    if any(marker in title_text for marker in ("<title>just a moment", "<title>access denied", "<title>attention required", "<title>captcha")):
                        raise AccessBlocked("Access challenge detected; stopped this source")
                    result = self.spider.parse(response)
                    self.logger.info("PARSE %s items=%s links=%s", url, len(result.items), len(result.urls))
                    accepted, rejected = self.pipeline.process(result.items, self.spider.name, self.spider.allowed)
                    def discover(db):
                        links = result.urls
                        identifiers = sorted({identifier for link in links if (identifier := self.spider.listing_id(link))})
                        if identifiers and self.spider.listing_id(url) is None:
                            family = self.spider.listing_family(url)
                            fingerprint = hashlib.sha256(json.dumps(identifiers).encode()).hexdigest()
                            duplicate = self.checkpoint.record_listing(db, self.run_id, url, family, fingerprint)
                            if duplicate:
                                self.logger.warning("REPEATED LISTING %s repeats %s; stop this pagination branch", url, duplicate)
                                links = [link for link in links if self.spider.listing_id(link) is not None
                                         or self.spider.listing_family(link) != family]
                        return self.scheduler.add(links, depth + 1, db)
                    saved = self.checkpoint.finish_page(self.run_id, url, accepted, rejected,
                                                        add_urls=discover)
                    duplicates = len(accepted) - saved
                    self.logger.info("ITEM SAVED count=%s SKIP DUPLICATE count=%s", saved, duplicates)
                except RobotsDenied as exc:
                    self.checkpoint.finish_page(self.run_id, url, status="skipped", error=str(exc))
                    self.logger.warning("SKIP ROBOTS %s %s", url, exc)
                except AccessBlocked as exc:
                    self.checkpoint.finish_page(self.run_id, url, status="failed", error=str(exc))
                    outcome = "blocked"
                    self.logger.error("ACCESS BLOCKED %s %s", url, exc)
                    break
                except TemporaryUnavailable as exc:
                    self.save_response(exc.response, url)
                    self.checkpoint.finish_page(self.run_id, url, status="failed", error=str(exc))
                    outcome = "unavailable"
                    self.logger.error("SOURCE UNAVAILABLE %s %s; resume later with --retry-failed", url, exc)
                    break
                except (DownloadError, ParseError, ValueError, KeyError, TypeError, AttributeError) as exc:
                    self.checkpoint.finish_page(self.run_id, url, status="failed", error=str(exc))
                    self.logger.error("ERROR %s %s", url, exc)
                if processed % self.settings.export_every == 0:
                    export_snapshot(self.checkpoint, self.run_id, self.data_dir)
            if outcome == "paused" and self.checkpoint.stats(self.run_id).get("pending", 0) == 0:
                outcome = "complete"
            if outcome == "complete" and self.checkpoint.stats(self.run_id).get("failed", 0):
                outcome = "completed_with_errors"
        except KeyboardInterrupt:
            outcome = "interrupted"
            self.logger.warning("Interrupted; inflight URL will be recovered on resume")
        except BaseException:
            outcome = "interrupted"
            raise
        finally:
            try:
                self.checkpoint.set_run_status(self.run_id, outcome)
                export_snapshot(self.checkpoint, self.run_id, self.data_dir)
            finally:
                self.downloader.close()
        stats = self.checkpoint.stats(self.run_id)
        self.logger.info("CRAWL FINISHED snapshot=%s status=%s stats=%s", self.run_id, outcome, stats)
        return {"run_id": self.run_id, "source": self.spider.name, "status": outcome,
                "processed_this_job": processed, **stats}
