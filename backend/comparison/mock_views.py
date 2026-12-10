"""Fake quick-commerce storefronts used to demo scraping/API techniques safely. Names are formatted differently per
platform on purpose, so product matching has real work to do."""
import re
from itertools import count
from django.conf import settings
from django.http import Http404, HttpResponse, JsonResponse

ITEMS = [("Amul Milk 500ml", 34, 32, 36), ("Tata Salt 1kg", 28, 26, 27), ("Aashirvaad Atta 5kg", 265, 259, 262),
         ("Fortune Oil 1L", 145, 149, 142), ("Maggi 70g", 14, 15, 14), ("Amul Butter 100g", 58, 56, 57),
         ("Parle-G 800g", 85, 82, 84), ("Coca-Cola 750ml", 40, 38, 39), ("Britannia Bread 400g", 45, 47, 44),
         ("Basmati Rice 1kg", 120, 115, 118)]
PLATFORMS = {"blinkit": (1, 10, lambda n: n), "zepto": (2, 8, lambda n: re.sub(r"(\d)(kg|g|ml|l)$", r"\1 \2", n).upper()),
             "bigbasket": (3, 45, lambda n: re.sub(r"(\d)L$", r"\1 Ltr", re.sub(r"(\d)kg$", r"\1 Kg", n)))}
PAGE = 4
_calls = count(1)

def _rows(platform):
    if platform not in PLATFORMS: raise Http404
    col, eta, fmt = PLATFORMS[platform]
    out = []
    for i, row in enumerate(ITEMS):
        out.append({"name": fmt(row[0]), "price": row[col], "mrp": row[col] + 3 + i % 4, "eta_minutes": eta,
                    "in_stock": not ((platform == "zepto" and i == 4) or (platform == "blinkit" and i == 7)),
                    "image": "https://placehold.co/120x120/png?text=" + row[0].split()[0]})
    return out

def _page(request, rows):
    p = max(int(request.GET.get("page", 1)), 1)
    return rows[(p - 1) * PAGE: p * PAGE], p, p * PAGE < len(rows)

def html_listing(request, platform):
    if settings.MOCK_FLAKY and next(_calls) % 4 == 0:
        return HttpResponse("slow down", status=429, headers={"Retry-After": "1"})
    rows, p, more = _page(request, _rows(platform))
    cards = "".join(f'<div class="product" data-available="{str(r["in_stock"]).lower()}" data-eta="{r["eta_minutes"]}">'
        f'<img src="{r["image"]}"><span class="name">{r["name"]}</span><span class="price">₹{r["price"]}</span>'
        f'<span class="mrp">₹{r["mrp"]}</span></div>' for r in rows)
    cards += '<div class="product"><span class="name">broken card without price</span></div>' if p == 1 else ""
    nxt = f'<a class="next" href="?page={p + 1}">next</a>' if more else ""
    return HttpResponse(f"<html><body>{cards}{nxt}</body></html>")

def json_listing(request, platform):
    if settings.MOCK_FLAKY and next(_calls) % 4 == 0:
        return JsonResponse({"detail": "rate limited"}, status=429, headers={"Retry-After": "1"})
    rows, p, more = _page(request, _rows(platform))
    nxt = request.build_absolute_uri(f"{request.path}?page={p + 1}") if more else None
    return JsonResponse({"items": rows, "next": nxt})
