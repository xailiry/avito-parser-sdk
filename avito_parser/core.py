import asyncio
import logging
import random
from typing import Optional, List
from urllib.parse import urlencode

from bs4 import BeautifulSoup, Tag
from playwright.async_api import async_playwright, Browser, BrowserContext, Page

from .models import AvitoItem
from .utils import DESKTOP_UA, parse_price_text

log = logging.getLogger(__name__)

class AvitoParser:
    """
    Core Avito parser using Playwright.
    Handles browser lifecycle, navigation, and HTML parsing.
    """
    
    BASE_URL = "https://www.avito.ru"

    def __init__(self, headless: bool = True):
        self.headless = headless
        self._pw = None
        self._browser: Optional[Browser] = None
        self._context: Optional[BrowserContext] = None
        self._page: Optional[Page] = None
        self._lock = asyncio.Lock()

    async def start(self):
        """Initialize browser and context."""
        if self._browser:
            return
        
        self._pw = await async_playwright().start()
        self._browser = await self._pw.chromium.launch(headless=self.headless)
        self._context = await self._browser.new_context(
            user_agent=DESKTOP_UA,
            viewport={"width": 1280, "height": 800}
        )
        self._page = await self._context.new_page()

    async def stop(self):
        """Close browser and stop playwright."""
        if self._browser:
            await self._browser.close()
        if self._pw:
            await self._pw.stop()

    async def _navigate_and_wait(self, url: str, wait_selector: str) -> Optional[str]:
        """Navigate to URL and wait for a specific selector to appear."""
        try:
            await self._page.goto(url, wait_until="domcontentloaded", timeout=30000)
            await self._page.wait_for_selector(wait_selector, timeout=10000)
            await asyncio.sleep(random.uniform(1.0, 2.0)) # Humanness delay
            return await self._page.content()
        except Exception as e:
            log.warning(f"Navigation to {url} failed: {e}")
            return None

    def _build_url(self, query: str, city_slug: str, category: str = "all") -> str:
        params = {"q": query}
        # Path structure: /city/category
        path = f"/{city_slug}"
        if category and category != "all":
            path = f"{path}/{category}"
        
        return f"{self.BASE_URL}{path}?{urlencode(params)}"

    async def search(self, query: str, city_slug: str = "rossiya") -> List[AvitoItem]:
        """Search for items and return a list of AvitoItem objects."""
        await self.start()
        url = self._build_url(query, city_slug)
        
        html = await self._navigate_and_wait(url, '[data-marker="item"]')
        if not html:
            return []

        soup = BeautifulSoup(html, "lxml")
        cards = soup.find_all(attrs={"data-marker": "item"})
        
        items = []
        for card in cards:
            item = self._parse_card(card)
            if item:
                items.append(item)
        return items

    def _parse_card(self, card: Tag) -> Optional[AvitoItem]:
        try:
            item_id = card.get("data-item-id")
            title_el = card.find(attrs={"data-marker": "item-title"})
            if not title_el: return None
            
            title = title_el.get_text(strip=True)
            url = title_el.get("href")
            
            price_el = card.find(attrs={"data-marker": "item-price-value"})
            price = parse_price_text(price_el.get_text(strip=True)) if price_el else 0
            
            loc_el = card.find(attrs={"data-marker": "item-address"})
            location = loc_el.get_text(strip=True) if loc_el else "Unknown"

            img_el = card.find("img", attrs={"data-marker": "item-photo"}) or card.find("img")
            image = img_el.get("src") or img_el.get("data-src") if img_el else None
            if image and image.startswith("//"):
                image = "https:" + image

            return AvitoItem(
                id=str(item_id),
                title=title,
                price=price,
                url=url,
                location=location,
                image=image
            )
        except Exception:
            return None

    async def fetch_details(self, item: AvitoItem) -> AvitoItem:
        """Fetch details (description, seller info) for a specific item."""
        await self.start()
        html = await self._navigate_and_wait(item.full_url, '[data-marker="item-view/item-description"]')
        if not html:
            return item

        soup = BeautifulSoup(html, "lxml")
        
        desc_el = soup.find(attrs={"data-marker": "item-view/item-description"})
        if desc_el:
            item.description = desc_el.get_text(strip=True)
            
        # Parse parameters
        params_list = soup.find_all(attrs={"data-marker": "item-view/item-params-list"})
        for p in params_list:
            items = p.find_all("li")
            for li in items:
                text = li.get_text(strip=True)
                if ":" in text:
                    key, val = text.split(":", 1)
                    item.params[key.strip()] = val.strip()

        # Seller info
        seller_el = soup.find(attrs={"data-marker": "seller-info/name"})
        if seller_el:
            item.seller_name = seller_el.get_text(strip=True)
            
        rating_el = soup.find(attrs={"data-marker": "seller-rating/score"})
        if rating_el:
            try:
                item.seller_rating = float(rating_el.get_text(strip=True).replace(",", "."))
            except: pass

        reviews_el = soup.find(attrs={"data-marker": "seller-rating/reviews-count"})
        if reviews_el:
            item.seller_reviews = parse_price_text(reviews_el.get_text(strip=True))

        item.detail_fetched = True
        return item
