from car_crawler.utils.url import normalize_url


class Scheduler:
    def __init__(self, checkpoint, run_id, spider, settings):
        self.checkpoint = checkpoint
        self.run_id = run_id
        self.spider = spider
        self.settings = settings
        self.checkpoint.seed_request_keys(run_id, spider)

    def add(self, urls, depth=0, db=None):
        if self.settings.max_depth is not None and depth > self.settings.max_depth:
            return 0
        if db is None:
            with self.checkpoint.transaction() as connection:
                return self.add(urls, depth, connection)
        count = (db.execute("SELECT count(*) FROM urls WHERE run_id=?", (self.run_id,)).fetchone()[0]
                 if self.settings.max_urls is not None else 0)
        added = 0
        for url in urls:
            if self.settings.max_urls is not None and count >= self.settings.max_urls:
                break
            url = normalize_url(url)
            if not url or not self.spider.allowed(url):
                continue
            claimed = db.execute("INSERT OR IGNORE INTO request_keys VALUES (?,?,?)",
                                 (self.run_id, self.spider.request_key(url), url)).rowcount
            if not claimed:
                continue
            changed = db.execute("INSERT OR IGNORE INTO urls(run_id, url, depth) VALUES (?, ?, ?)", (self.run_id, url, depth)).rowcount
            added += changed
            count += changed
        return added

    def next(self):
        with self.checkpoint.transaction() as db:
            row = db.execute("SELECT url, depth FROM urls WHERE run_id=? AND status='pending' ORDER BY sequence LIMIT 1", (self.run_id,)).fetchone()
            if row is None:
                return None
            db.execute("UPDATE urls SET status='inflight', attempts=attempts+1 WHERE run_id=? AND url=?", (self.run_id, row["url"]))
            return row["url"], row["depth"]
