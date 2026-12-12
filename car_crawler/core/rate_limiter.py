import time
from car_crawler.utils.url import origin


class RateLimiter:
    def __init__(self, delay, clock=time.monotonic, sleep=time.sleep):
        self.delay = delay
        self.clock = clock
        self.sleep = sleep
        self.last = {}
        self.overrides = {}

    def set_delay(self, url, delay):
        key = origin(url)
        self.overrides[key] = max(self.overrides.get(key, 0), delay)

    def wait(self, url):
        key = origin(url)
        interval = max(self.delay, self.overrides.get(key, 0))
        if key in self.last:
            self.sleep(max(0, interval - (self.clock() - self.last[key])))
        self.last[key] = self.clock()
