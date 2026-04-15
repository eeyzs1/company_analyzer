import re
import logging
from typing import Optional
from urllib.parse import quote

import httpx
from bs4 import BeautifulSoup

from app.crawlers.location_resolver import LocationResolver, PROVINCE_CITY_MAP, CITY_PROVINCE_MAP, MUNICIPALITIES

logger = logging.getLogger(__name__)


class SearchLocationResolver(LocationResolver):
    def __init__(self):
        super().__init__()
        self._headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
            "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
        }

    async def resolve_async(self, company_name: str) -> dict:
        result = self._resolve_from_name(company_name)
        if result:
            logger.info(f"Name-based location resolved for '{company_name}': {result}")
            return result

        logger.info(f"Name-based resolution failed for '{company_name}', trying search-based resolution")
        search_result = await self._resolve_via_search(company_name)
        if search_result:
            logger.info(f"Search-based location resolved for '{company_name}': {search_result}")
            return search_result

        logger.warning(f"All location resolution failed for '{company_name}'")
        return {"province": None, "city": None, "code": None}

    async def _resolve_via_search(self, company_name: str) -> Optional[dict]:
        baidu_result = await self._resolve_via_baidu(company_name)
        if baidu_result:
            return baidu_result

        bing_result = await self._resolve_via_bing(company_name)
        if bing_result:
            return bing_result

        return None

    async def _resolve_via_baidu(self, company_name: str) -> Optional[dict]:
        try:
            url = f"https://www.baidu.com/s?wd={quote(company_name + ' 注册地 工商信息')}"
            async with httpx.AsyncClient(
                headers=self._headers,
                follow_redirects=True,
                timeout=15.0,
            ) as client:
                response = await client.get(url)
                response.raise_for_status()
                html = response.text

            return self._extract_location_from_text(html, company_name)
        except Exception as e:
            logger.warning(f"Baidu search location resolution failed: {e}")
            return None

    async def _resolve_via_bing(self, company_name: str) -> Optional[dict]:
        try:
            url = f"https://cn.bing.com/search?q={quote(company_name + ' 注册地址')}"
            async with httpx.AsyncClient(
                headers=self._headers,
                follow_redirects=True,
                timeout=15.0,
            ) as client:
                response = await client.get(url)
                response.raise_for_status()
                html = response.text

            return self._extract_location_from_text(html, company_name)
        except Exception as e:
            logger.warning(f"Bing search location resolution failed: {e}")
            return None

    def _extract_location_from_text(self, html: str, company_name: str) -> Optional[dict]:
        soup = BeautifulSoup(html, "html.parser")
        text = soup.get_text(separator=" ", strip=True)

        address_patterns = [
            rf'{re.escape(company_name)}.*?(?:注册地|住所|地址|所在地|位于)[：:\s]*([^\s,，。；;]+)',
            r'(?:注册地|住所|地址|所在地|位于)[：:\s]*([^\s,，。；;]{2,30}(?:省|市|区|县))',
        ]

        for pattern in address_patterns:
            match = re.search(pattern, text)
            if match:
                address = match.group(1)
                location = self._parse_address_to_location(address)
                if location:
                    return location

        return self._scan_text_for_location(text)

    def _parse_address_to_location(self, address: str) -> Optional[dict]:
        for municipality in MUNICIPALITIES:
            if municipality in address:
                info = PROVINCE_CITY_MAP.get(municipality, {})
                return {
                    "province": info.get("province", municipality + "市"),
                    "city": municipality + "市",
                    "code": info.get("code"),
                }

        for city_name, province_name in CITY_PROVINCE_MAP.items():
            if city_name in address:
                province_info = PROVINCE_CITY_MAP.get(province_name, {})
                return {
                    "province": province_info.get("province", province_name),
                    "city": city_name + "市",
                    "code": province_info.get("code"),
                }

        for province_name, info in PROVINCE_CITY_MAP.items():
            if province_name in address:
                return {
                    "province": info["province"],
                    "city": None,
                    "code": info["code"],
                }

        return None

    def _scan_text_for_location(self, text: str) -> Optional[dict]:
        province_pattern = r'([\u4e00-\u9fff]{2,6}(?:省|自治区|特别行政区))'
        city_pattern = r'([\u4e00-\u9fff]{2,6}(?:市))'

        for match in re.finditer(city_pattern, text):
            city_full = match.group(1)
            city_name = city_full.replace("市", "")
            if city_name in CITY_PROVINCE_MAP:
                province_name = CITY_PROVINCE_MAP[city_name]
                province_info = PROVINCE_CITY_MAP.get(province_name, {})
                return {
                    "province": province_info.get("province", province_name),
                    "city": city_full,
                    "code": province_info.get("code"),
                }

        for match in re.finditer(province_pattern, text):
            province_full = match.group(1)
            for province_name, info in PROVINCE_CITY_MAP.items():
                if province_name in province_full:
                    return {
                        "province": info["province"],
                        "city": None,
                        "code": info["code"],
                    }

        return None

    def resolve_from_fallback_data(self, fallback_data: dict, company_name: str) -> Optional[dict]:
        if not fallback_data:
            return None

        address_fields = ["registered_address", "address", "注册地址", "住所", "经营场所"]
        for field in address_fields:
            address = fallback_data.get(field)
            if address and isinstance(address, str):
                location = self._parse_address_to_location(address)
                if location:
                    logger.info(f"Location resolved from fallback data field '{field}': {location}")
                    return location

        full_name = fallback_data.get("company_name", "")
        if full_name and full_name != company_name:
            location = self._resolve_from_name(full_name)
            if location:
                logger.info(f"Location resolved from fallback company name '{full_name}': {location}")
                return location

        for source_name, source_data in fallback_data.items():
            if isinstance(source_data, dict):
                for field in address_fields:
                    address = source_data.get(field)
                    if address and isinstance(address, str):
                        location = self._parse_address_to_location(address)
                        if location:
                            return location

        return None
