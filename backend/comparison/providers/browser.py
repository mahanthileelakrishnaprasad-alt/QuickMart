from .base import BaseProvider, ProviderError
from .html import parse_cards

class PlaywrightProvider(BaseProvider):
    """For JS-rendered pages on sites whose terms PERMIT automation. Needs: pip install playwright && playwright install chromium."""
    def fetch(self):
        try: from playwright.sync_api import sync_playwright
        except ImportError as e: raise ProviderError("playwright not installed") from e
        if not self.allowed(self.url): raise ProviderError("robots.txt disallows")
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True); page = browser.new_page(user_agent=self.session.headers["User-Agent"])
            page.goto(self.url, timeout=30000); page.wait_for_selector("div.product", timeout=15000)
            html = page.content(); browser.close()
        return parse_cards(html)[0]
