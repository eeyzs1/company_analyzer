from typing import Optional

from app.crawlers.base import BaseCrawler


class BusinessCrawler(BaseCrawler):
    async def crawl(self, company_name: str) -> dict:
        results = {}
        tianyancha_data = await self._crawl_tianyancha(company_name)
        if tianyancha_data:
            results["tianyancha"] = tianyancha_data

        qichacha_data = await self._crawl_qichacha(company_name)
        if qichacha_data:
            results["qichacha"] = qichacha_data

        merged = self._merge_results(results, company_name)
        return merged

    async def _crawl_tianyancha(self, company_name: str) -> Optional[dict]:
        html = await self._fetch(f"https://www.tianyancha.com/search?key={company_name}")
        if not html:
            return None

        soup = self._parse_html(html)
        return {
            "source": "tianyancha",
            "company_name": company_name,
            "legal_representative": self._extract_text(soup, ".legal-person-name"),
            "registered_capital": self._extract_text(soup, ".reg-capital"),
            "founded_date": self._extract_text(soup, ".found-date"),
            "business_scope": self._extract_text(soup, ".business-scope"),
            "operating_status": self._extract_text(soup, ".oper-status"),
        }

    async def _crawl_qichacha(self, company_name: str) -> Optional[dict]:
        html = await self._fetch(f"https://www.qcc.com/web/search?key={company_name}")
        if not html:
            return None

        soup = self._parse_html(html)
        return {
            "source": "qichacha",
            "company_name": company_name,
            "legal_representative": self._extract_text(soup, ".legal-person"),
            "registered_capital": self._extract_text(soup, ".capital"),
            "founded_date": self._extract_text(soup, ".establish-date"),
            "business_scope": self._extract_text(soup, ".scope"),
            "operating_status": self._extract_text(soup, ".status"),
        }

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

        return merged
