import logging, re
from bs4 import BeautifulSoup
from .base import BaseProvider, RawItem

log = logging.getLogger(__name__)
money = lambda s: float(re.sub(r"[^\d.]", "", s))

def parse_cards(html):
    """HTML parsing with BeautifulSoup + CSS selectors. Malformed cards are skipped, not fatal."""
    soup, items = BeautifulSoup(html, "html.parser"), []
    for c in soup.select("div.product"):
        try:
            items.append(RawItem(name=c.select_one(".name").get_text(strip=True), price=money(c.select_one(".price").text),
                mrp=money(c.select_one(".mrp").text) if c.select_one(".mrp") else None,
                available=c.get("data-available") == "true", delivery_minutes=int(c.get("data-eta") or 0) or None,
                image_url=c.select_one("img")["src"]))
        except (AttributeError, ValueError, KeyError, TypeError):
            log.warning("skipping malformed product card")
    return items, soup.select_one("a.next") is not None

class HtmlProvider(BaseProvider):
    def fetch(self):
        items, page = [], 1
        while page <= self.max_pages:                       # pagination: ?page=N until there is no "next" link
            batch, has_next = parse_cards(self.get(self.url, page=page).text)
            items += batch
            if not has_next or not batch: break
            page += 1
        return items
