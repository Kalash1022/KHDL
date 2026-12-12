from dataclasses import asdict, dataclass, replace


@dataclass(frozen=True)
class Settings:
    delay: float = 1.0
    timeout: float = 15.0
    retries: int = 3
    backoff: float = 1.0
    max_pages: int | None = 50
    max_depth: int | None = 3
    max_urls: int | None = 10000
    max_bytes: int = 5_000_000
    export_every: int = 25
    user_agent: str = "CarCrawler/0.1"

    def __post_init__(self):
        import math
        for name in ("delay", "timeout", "backoff"):
            if not math.isfinite(getattr(self, name)):
                raise ValueError(f"{name} must be finite")
        if self.delay < 0 or self.timeout <= 0 or self.backoff < 0:
            raise ValueError("delay/backoff >= 0 and timeout > 0 required")
        if self.retries < 0:
            raise ValueError("retries must be >= 0")
        for name in ("max_pages", "max_depth", "max_urls"):
            value = getattr(self, name)
            minimum = 0 if name == "max_depth" else 1
            if value is not None and (type(value) is not int or value < minimum):
                raise ValueError(f"{name} must be None or an integer >= {minimum}")
        if min(self.max_bytes, self.export_every) < 1:
            raise ValueError("size/export limits must be > 0")
        if not self.user_agent.strip() or any(c in self.user_agent for c in "\r\n"):
            raise ValueError("Invalid User-Agent")

    def to_dict(self):
        return asdict(self)

    @classmethod
    def for_source(cls, source, saved=None):
        settings = cls(**saved) if saved is not None else cls()
        if source in ("bonbanh", "chotot", "oto"):
            return replace(settings, max_pages=None, max_depth=None, max_urls=None,
                           delay=0.5, export_every=max(250, settings.export_every))
        return settings
