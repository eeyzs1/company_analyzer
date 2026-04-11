import logging
from typing import Optional
from urllib.parse import quote

from app.crawlers.base import BaseCrawler

logger = logging.getLogger(__name__)


class BusinessCrawler(BaseCrawler):
    async def crawl(self, company_name: str) -> dict:
        results = {}
        aiqicha_data = await self._crawl_aiqicha(company_name)
        if aiqicha_data:
            results["aiqicha"] = aiqicha_data

        tianyancha_data = await self._crawl_tianyancha(company_name)
        if tianyancha_data:
            results["tianyancha"] = tianyancha_data

        qcc_data = await self._crawl_qichacha(company_name)
        if qcc_data:
            results["qichacha"] = qcc_data

        merged = self._merge_results(results, company_name)
        return merged

    async def _crawl_aiqicha(self, company_name: str) -> Optional[dict]:
        try:
            url = f"https://aiqicha.baidu.com/s?q={quote(company_name)}"
            html = await self._fetch_page(url, wait_selector=".header-name", wait_timeout=8000)
            if not html:
                return None

            soup = self._parse_html(html)

            first_result = soup.select_one(".search-result-name a")
            if not first_result:
                first_result = soup.select_one(".header-name")
            if not first_result:
                first_result = soup.select_one("a[href*='/company_detail/']")

            detail_url = None
            if first_result and first_result.get("href"):
                href = first_result.get("href")
                if href.startswith("/"):
                    detail_url = f"https://aiqicha.baidu.com{href}"
                else:
                    detail_url = href

            if detail_url:
                detail_html = await self._fetch_page(detail_url, wait_selector=".detail-header", wait_timeout=8000)
                if detail_html:
                    soup = self._parse_html(detail_html)
                    return self._parse_aiqicha_detail(soup, company_name)

            return self._parse_aiqicha_search(soup, company_name)
        except Exception as e:
            logger.warning(f"aiqicha crawl failed: {e}")
            return None

    def _parse_aiqicha_detail(self, soup, company_name: str) -> dict:
        data = {"source": "aiqicha", "company_name": company_name}

        name_el = soup.select_one(".detail-header .name") or soup.select_one("h1")
        if name_el:
            data["company_name"] = name_el.get_text(strip=True)

        for row in soup.select(".detail-table tr, .info-table tr, .basic-info tr"):
            cells = row.select("td, th")
            if len(cells) >= 2:
                label = cells[0].get_text(strip=True)
                value = cells[1].get_text(strip=True)
                if "法定代表人" in label or "法人" in label:
                    data["legal_representative"] = value
                elif "注册资本" in label:
                    data["registered_capital"] = value
                elif "成立日期" in label or "成立时间" in label:
                    data["founded_date"] = value
                elif "经营范围" in label:
                    data["business_scope"] = value
                elif "经营状态" in label or "企业状态" in label:
                    data["operating_status"] = value
                elif "行业" in label:
                    data["industry"] = value
                elif "企业类型" in label:
                    data["company_type"] = value

        for item in soup.select(".detail-item, .info-item"):
            label_el = item.select_one(".label, .info-label")
            value_el = item.select_one(".value, .info-value")
            if label_el and value_el:
                label = label_el.get_text(strip=True)
                value = value_el.get_text(strip=True)
                if "法定代表人" in label or "法人" in label:
                    data["legal_representative"] = value
                elif "注册资本" in label:
                    data["registered_capital"] = value
                elif "成立日期" in label or "成立时间" in label:
                    data["founded_date"] = value
                elif "经营范围" in label:
                    data["business_scope"] = value
                elif "经营状态" in label:
                    data["operating_status"] = value

        return data

    def _parse_aiqicha_search(self, soup, company_name: str) -> dict:
        data = {"source": "aiqicha", "company_name": company_name}

        for item in soup.select(".search-result-item, .result-item"):
            name_el = item.select_one(".search-result-name, .name")
            if name_el:
                text = name_el.get_text(strip=True)
                if company_name in text:
                    data["company_name"] = text

            for detail in item.select(".search-result-detail, .detail"):
                text = detail.get_text(strip=True)
                if "注册资本" in text:
                    parts = text.split("注册资本")
                    if len(parts) > 1:
                        data["registered_capital"] = parts[1].split()[0] if parts[1].split() else None
                if "成立" in text:
                    parts = text.split("成立")
                    if len(parts) > 1:
                        data["founded_date"] = parts[1].split()[0] if parts[1].split() else None

        return data

    async def _crawl_tianyancha(self, company_name: str) -> Optional[dict]:
        try:
            url = f"https://www.tianyancha.com/search?key={quote(company_name)}"
            html = await self._fetch_page(url, wait_timeout=8000)
            if not html:
                return None

            soup = self._parse_html(html)
            data = {"source": "tianyancha", "company_name": company_name}

            name_el = soup.select_one(".company-name a, .index_name__zYkwH a, [class*='name'] a")
            if name_el:
                data["company_name"] = name_el.get_text(strip=True)

            for row in soup.select(".search-result-item, [class*='search-result'], .index_search-result__2SjTf"):
                text = row.get_text(strip=True)
                if "法定代表人" in text:
                    idx = text.find("法定代表人")
                    data["legal_representative"] = text[idx:idx + 20].replace("法定代表人", "").strip()
                if "注册资本" in text:
                    idx = text.find("注册资本")
                    data["registered_capital"] = text[idx:idx + 20].replace("注册资本", "").strip()

            return data
        except Exception as e:
            logger.warning(f"tianyancha crawl failed: {e}")
            return None

    async def _crawl_qichacha(self, company_name: str) -> Optional[dict]:
        try:
            url = f"https://www.qcc.com/web/search?key={quote(company_name)}"
            html = await self._fetch_page(url, wait_timeout=8000)
            if not html:
                return None

            soup = self._parse_html(html)
            data = {"source": "qichacha", "company_name": company_name}

            name_el = soup.select_one(".company-name a, .ma_h1 a, [class*='company-name'] a")
            if name_el:
                data["company_name"] = name_el.get_text(strip=True)

            for item in soup.select(".search-result, [class*='search-result']"):
                text = item.get_text(strip=True)
                if "法定代表人" in text:
                    idx = text.find("法定代表人")
                    data["legal_representative"] = text[idx:idx + 20].replace("法定代表人", "").strip()
                if "注册资本" in text:
                    idx = text.find("注册资本")
                    data["registered_capital"] = text[idx:idx + 20].replace("注册资本", "").strip()

            return data
        except Exception as e:
            logger.warning(f"qichacha crawl failed: {e}")
            return None

    def _extract_text(self, soup, selector: str) -> Optional[str]:
        element = soup.select_one(selector)
        return element.get_text(strip=True) if element else None

    def _merge_results(self, results: dict, company_name: str = "") -> dict:
        merged = {
            "company_name": company_name,
            "legal_representative": None,
            "registered_capital": None,
            "founded_date": None,
            "business_scope": None,
            "operating_status": None,
            "industry": None,
            "sources": list(results.keys()),
        }

        for source_name, data in results.items():
            if not merged["company_name"] and data.get("company_name"):
                merged["company_name"] = data["company_name"]
            if not merged["legal_representative"] and data.get("legal_representative"):
                merged["legal_representative"] = data["legal_representative"]
            if not merged["registered_capital"] and data.get("registered_capital"):
                merged["registered_capital"] = data["registered_capital"]
            if not merged["founded_date"] and data.get("founded_date"):
                merged["founded_date"] = data["founded_date"]
            if not merged["business_scope"] and data.get("business_scope"):
                merged["business_scope"] = data["business_scope"]
            if not merged["operating_status"] and data.get("operating_status"):
                merged["operating_status"] = data["operating_status"]
            if not merged["industry"] and data.get("industry"):
                merged["industry"] = data["industry"]

        return merged
