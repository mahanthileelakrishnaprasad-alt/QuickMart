"""Normalisation + cross-platform product matching + refresh orchestration."""
import difflib, re
from django.utils.text import slugify
from .models import CatalogProduct, Platform, ProductPrice
from .providers import PROVIDERS, ProviderError, get_sources

UNITS = {"kg": ("g", 1000), "g": ("g", 1), "gm": ("g", 1), "l": ("ml", 1000), "ltr": ("ml", 1000),
         "litre": ("ml", 1000), "ml": ("ml", 1)}
SIZE_RE = re.compile(r"(\d+(?:\.\d+)?)\s*(kg|gm|g|ltr|litre|l|ml)\b")

def size_key(name):
    """'Fortune Oil 1 Ltr' and 'Fortune Oil 1L' -> 'ml:1000'. Sizes must match exactly to be the same product."""
    m = SIZE_RE.search(name.lower())
    if not m: return ""
    base, mult = UNITS[m.group(2)]
    return f"{base}:{float(m.group(1)) * mult:g}"

def normalize(name):
    n = SIZE_RE.sub(" ", name.lower())
    return " ".join(re.sub(r"[^a-z0-9 ]", " ", n).split())

def match_or_create(raw):
    norm, key = normalize(raw.name), size_key(raw.name)
    best = difflib.get_close_matches(norm, list(CatalogProduct.objects.filter(size_key=key).values_list("normalized_name", flat=True)), n=1, cutoff=0.85)
    if best:
        return CatalogProduct.objects.filter(normalized_name=best[0], size_key=key).first()
    return CatalogProduct.objects.create(name=raw.name, normalized_name=norm, size_key=key, image_url=raw.image_url)

def refresh_all(log=print):
    summary = {}
    for src in get_sources():
        platform, _ = Platform.objects.get_or_create(slug=slugify(src["name"]), defaults={"name": src["name"]})
        try:
            items = PROVIDERS[src["type"]](src["name"], src["url"]).fetch()
        except ProviderError as e:
            summary[src["name"]] = {"error": str(e)}; log(f"{src['name']}: FAILED {e}"); continue
        for it in items:
            cp = match_or_create(it)
            ProductPrice.objects.update_or_create(product=cp, platform=platform, defaults={
                "price": it.price, "mrp": it.mrp, "available": it.available, "delivery_minutes": it.delivery_minutes})
        summary[src["name"]] = {"updated": len(items)}; log(f"{src['name']}: {len(items)} prices updated")
    return summary
