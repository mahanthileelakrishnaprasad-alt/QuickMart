import logging
from .base import BaseProvider, RawItem

log = logging.getLogger(__name__)

class JsonApiProvider(BaseProvider):
    """JSON parsing + cursor pagination (follows the `next` URL). Expected item keys: name, price, mrp, in_stock, eta_minutes, image."""
    def fetch(self):
        items, url = [], self.url
        for _ in range(self.max_pages):
            data = self.get(url).json()
            for d in data.get("items", []):
                try:
                    items.append(RawItem(name=d["name"], price=float(d["price"]), mrp=float(d["mrp"]) if d.get("mrp") else None,
                        available=bool(d.get("in_stock", True)), delivery_minutes=d.get("eta_minutes"), image_url=d.get("image", "")))
                except (KeyError, TypeError, ValueError):
                    log.warning("skipping malformed JSON item %r", d)
            url = data.get("next")
            if not url: break
        return items
