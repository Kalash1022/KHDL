from dataclasses import dataclass, field
import json


@dataclass
class Response:
    url: str
    status: int
    headers: dict
    body: bytes
    encoding: str = "utf-8"
    request_url: str = ""
    fetched_at: str = ""

    @property
    def text(self):
        return self.body.decode(self.encoding or "utf-8", errors="replace")

    def json(self):
        return json.loads(self.body.decode("utf-8-sig"))


@dataclass
class ParseResult:
    items: list[dict] = field(default_factory=list)
    urls: list[str] = field(default_factory=list)
