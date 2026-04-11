import asyncio
import random
from typing import Optional

import httpx
from bs4 import BeautifulSoup

from app.config import settings


USER_AGENTS = [
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:121.0) Gecko/20100101 Firefox/121.0",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.2 Safari/605.1.15",
]


class BaseCrawler:
    def __init__(self, rate_limit: Optional[float] = None, max_retries: Optional[int] = None):
        self.rate_limit = rate_limit or settings.CRAWL_RATE_LIMIT
        self.max_retries = max_retries or settings.CRAWL_MAX_RETRIES
        self.semaphore = asyncio.Semaphore(int(self.rate_limit))

    def _get_headers(self) -> dict:
        return {
            "User-Agent": random.choice(USER_AGENTS),
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
            "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
        }

    async def _fetch(self, url: str, params: Optional[dict] = None) -> Optional[str]:
        async with self.semaphore:
            for attempt in range(self.max_retries):
                try:
                    async with httpx.AsyncClient(
                        headers=self._get_headers(),
                        follow_redirects=True,
                        timeout=30.0,
                    ) as client:
                        response = await client.get(url, params=params)
                        response.raise_for_status()
                        return response.text
                except (httpx.HTTPError, httpx.TimeoutException) as e:
                    wait_time = settings.CRAWL_RETRY_BACKOFF * (2 ** attempt)
                    if attempt < self.max_retries - 1:
                        await asyncio.sleep(wait_time)
                    else:
                        return None
        return None

    async def _fetch_json(self, url: str, params: Optional[dict] = None) -> Optional[dict]:
        async with self.semaphore:
            for attempt in range(self.max_retries):
                try:
                    async with httpx.AsyncClient(
                        headers=self._get_headers(),
                        follow_redirects=True,
                        timeout=30.0,
                    ) as client:
                        response = await client.get(url, params=params)
                        response.raise_for_status()
                        return response.json()
                except (httpx.HTTPError, httpx.TimeoutException) as e:
                    wait_time = settings.CRAWL_RETRY_BACKOFF * (2 ** attempt)
                    if attempt < self.max_retries - 1:
                        await asyncio.sleep(wait_time)
                    else:
                        return None
        return None

    def _parse_html(self, html: str) -> BeautifulSoup:
        return BeautifulSoup(html, "html.parser")

    async def crawl(self, company_name: str) -> dict:
        raise NotImplementedError
