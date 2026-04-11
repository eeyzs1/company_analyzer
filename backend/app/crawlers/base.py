import asyncio
import random
import logging
from typing import Optional

import httpx
from bs4 import BeautifulSoup

from app.config import settings

logger = logging.getLogger(__name__)

USER_AGENTS = [
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:133.0) Gecko/20100101 Firefox/133.0",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.2 Safari/605.1.15",
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
]

STEALTH_JS = """
() => {
    Object.defineProperty(navigator, 'webdriver', { get: () => undefined });
    Object.defineProperty(navigator, 'languages', { get: () => ['zh-CN', 'zh', 'en'] });
    Object.defineProperty(navigator, 'plugins', { get: () => [1, 2, 3, 4, 5] });
    window.chrome = { runtime: {} };
    const originalQuery = window.navigator.permissions.query;
    window.navigator.permissions.query = (parameters) =>
        parameters.name === 'notifications'
            ? Promise.resolve({ state: Notification.permission })
            : originalQuery(parameters);
    const canvas = document.createElement('canvas');
    const gl = canvas.getContext('webgl');
    const debugInfo = gl.getExtension('WEBGL_debug_renderer_info');
    if (debugInfo) {
        Object.defineProperty(gl, 'getParameter', {
            value: (param) => {
                if (param === debugInfo.UNMASKED_VENDOR_WEBGL) return 'Google Inc. (NVIDIA)';
                if (param === debugInfo.UNMASKED_RENDERER_WEBGL) return 'ANGLE (NVIDIA, NVIDIA GeForce GTX 1060, OpenGL 4.5)';
                return gl.getParameter(param);
            }
        });
    }
}
"""


class BaseCrawler:
    def __init__(self, rate_limit: Optional[float] = None, max_retries: Optional[int] = None):
        self.rate_limit = rate_limit or settings.CRAWL_RATE_LIMIT
        self.max_retries = max_retries or settings.CRAWL_MAX_RETRIES
        self.semaphore = asyncio.Semaphore(int(self.rate_limit))
        self._playwright = None
        self._browser = None

    def _get_headers(self) -> dict:
        return {
            "User-Agent": random.choice(USER_AGENTS),
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,*/*;q=0.8",
            "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
            "Accept-Encoding": "gzip, deflate, br",
            "Connection": "keep-alive",
            "Upgrade-Insecure-Requests": "1",
            "Sec-Fetch-Dest": "document",
            "Sec-Fetch-Mode": "navigate",
            "Sec-Fetch-Site": "none",
            "Sec-Fetch-User": "?1",
            "Cache-Control": "max-age=0",
        }

    async def _get_browser(self):
        if self._browser is None:
            from playwright.async_api import async_playwright
            self._playwright = await async_playwright().start()
            self._browser = await self._playwright.chromium.launch(
                headless=settings.CRAWL_HEADLESS,
                args=[
                    "--disable-blink-features=AutomationControlled",
                    "--disable-dev-shm-usage",
                    "--no-sandbox",
                    "--disable-setuid-sandbox",
                    "--disable-infobars",
                    "--window-size=1920,1080",
                    "--start-maximized",
                ],
            )
        return self._browser

    async def _fetch_page(self, url: str, wait_selector: Optional[str] = None, wait_timeout: int = 10000) -> Optional[str]:
        async with self.semaphore:
            for attempt in range(self.max_retries):
                context = None
                try:
                    browser = await self._get_browser()
                    context = await browser.new_context(
                        user_agent=random.choice(USER_AGENTS),
                        viewport={"width": 1920, "height": 1080},
                        locale="zh-CN",
                        timezone_id="Asia/Shanghai",
                        java_script_enabled=True,
                    )

                    await context.add_init_script(STEALTH_JS)

                    page = await context.new_page()
                    page.set_default_timeout(settings.CRAWL_PAGE_TIMEOUT)
                    page.set_default_navigation_timeout(settings.CRAWL_NAVIGATION_TIMEOUT)

                    await page.goto(url, wait_until="domcontentloaded")

                    if wait_selector:
                        await page.wait_for_selector(wait_selector, timeout=wait_timeout)
                    else:
                        await page.wait_for_load_state("networkidle", timeout=wait_timeout)

                    await asyncio.sleep(random.uniform(1.0, 3.0))

                    content = await page.content()
                    return content

                except Exception as e:
                    logger.warning(f"Playwright fetch attempt {attempt + 1}/{self.max_retries} failed for {url}: {e}")
                    if attempt < self.max_retries - 1:
                        wait_time = settings.CRAWL_RETRY_BACKOFF * (2 ** attempt) + random.uniform(0, 1)
                        await asyncio.sleep(wait_time)
                    else:
                        logger.error(f"All {self.max_retries} attempts failed for {url}")
                        return None
                finally:
                    if context:
                        try:
                            await context.close()
                        except Exception:
                            pass

        return None

    async def _fetch(self, url: str, params: Optional[dict] = None) -> Optional[str]:
        if settings.CRAWL_USE_PLAYWRIGHT:
            full_url = url
            if params:
                query = "&".join(f"{k}={v}" for k, v in params.items())
                full_url = f"{url}?{query}"
            return await self._fetch_page(full_url)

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
                    logger.warning(f"httpx fetch attempt {attempt + 1}/{self.max_retries} failed for {url}: {e}")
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
                    logger.warning(f"httpx fetch_json attempt {attempt + 1}/{self.max_retries} failed for {url}: {e}")
                    wait_time = settings.CRAWL_RETRY_BACKOFF * (2 ** attempt)
                    if attempt < self.max_retries - 1:
                        await asyncio.sleep(wait_time)
                    else:
                        return None
        return None

    async def _fetch_api(self, url: str, headers: Optional[dict] = None, params: Optional[dict] = None) -> Optional[dict]:
        req_headers = self._get_headers()
        req_headers.update(headers or {})
        req_headers["Accept"] = "application/json, text/plain, */*"
        req_headers["Referer"] = url.split("?")[0]

        async with self.semaphore:
            for attempt in range(self.max_retries):
                try:
                    async with httpx.AsyncClient(
                        headers=req_headers,
                        follow_redirects=True,
                        timeout=30.0,
                    ) as client:
                        response = await client.get(url, params=params)
                        response.raise_for_status()
                        return response.json()
                except (httpx.HTTPError, httpx.TimeoutException) as e:
                    logger.warning(f"API fetch attempt {attempt + 1}/{self.max_retries} failed for {url}: {e}")
                    wait_time = settings.CRAWL_RETRY_BACKOFF * (2 ** attempt)
                    if attempt < self.max_retries - 1:
                        await asyncio.sleep(wait_time)
                    else:
                        return None
        return None

    def _parse_html(self, html: str) -> BeautifulSoup:
        return BeautifulSoup(html, "html.parser")

    async def close(self):
        if self._browser:
            try:
                await self._browser.close()
            except Exception:
                pass
        if self._playwright:
            try:
                await self._playwright.stop()
            except Exception:
                pass
        self._browser = None
        self._playwright = None

    async def crawl(self, company_name: str) -> dict:
        raise NotImplementedError
