import logging, time
from dataclasses import dataclass
from urllib.parse import urlparse
from urllib.robotparser import RobotFileParser
import requests

log = logging.getLogger(__name__)
UA = "QuickMartBot/1.0 (price-comparison demo)"

class ProviderError(Exception): pass

@dataclass
class RawItem:
    name: str
    price: float
    mrp: float | None = None
    available: bool = True
    delivery_minutes: int | None = None
    image_url: str = ""

class BaseProvider:
    """Polite HTTP client: robots.txt check, delay between calls, retry with backoff, honours 429 Retry-After."""
    max_pages = 50
    def __init__(self, platform, url, delay=0.1, retries=4, timeout=10):
        self.platform, self.url, self.delay, self.retries, self.timeout = platform, url, delay, retries, timeout
        self.session = requests.Session(); self.session.headers["User-Agent"] = UA
        self._robots = None
    def allowed(self, url):
        if self._robots is None:
            p = urlparse(url); self._robots = RobotFileParser()
            try: self._robots.parse(self.session.get(f"{p.scheme}://{p.netloc}/robots.txt", timeout=self.timeout).text.splitlines())
            except requests.RequestException: self._robots.parse([])   # unreachable robots.txt => no rules
        return self._robots.can_fetch(UA, url)
    def get(self, url, **params):
        if not self.allowed(url): raise ProviderError(f"{self.platform}: robots.txt disallows {url}")
        for attempt in range(self.retries):
            try:
                r = self.session.get(url, params=params or None, timeout=self.timeout)
                if r.status_code == 429:                                   # rate limited -> wait as told
                    wait = float(r.headers.get("Retry-After", 2 ** attempt)); log.warning("%s: 429, sleeping %ss", self.platform, wait)
                    time.sleep(wait); continue
                r.raise_for_status(); time.sleep(self.delay); return r
            except requests.RequestException as e:                         # network / 5xx -> exponential backoff
                log.warning("%s: %s (attempt %d)", self.platform, e, attempt + 1); time.sleep(0.5 * 2 ** attempt)
        raise ProviderError(f"{self.platform}: giving up on {url}")
    def fetch(self): raise NotImplementedError
