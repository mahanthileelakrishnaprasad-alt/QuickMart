import json, os
from django.conf import settings
from .base import BaseProvider, ProviderError, RawItem
from .browser import PlaywrightProvider
from .html import HtmlProvider
from .json_api import JsonApiProvider

PROVIDERS = {"html": HtmlProvider, "json": JsonApiProvider, "browser": PlaywrightProvider}

def get_sources():
    """Real deployments set PLATFORM_SOURCES to PERMITTED endpoints. Default = the built-in mock sites (/mock/...)."""
    if os.environ.get("PLATFORM_SOURCES"): return json.loads(os.environ["PLATFORM_SOURCES"])
    b = settings.MOCK_BASE_URL.rstrip("/")
    return [{"name": "Blinkit", "type": "html", "url": f"{b}/mock/blinkit/"},
            {"name": "Zepto", "type": "json", "url": f"{b}/mock/zepto/api/products/"},
            {"name": "BigBasket", "type": "json", "url": f"{b}/mock/bigbasket/api/products/"}]
