import logging
from typing import Optional, List
import re
from urllib.parse import quote

from app.crawlers.base import BaseCrawler

logger = logging.getLogger(__name__)


class JobCrawler(BaseCrawler):
    async def crawl(self, company_name: str) -> dict:
        results = {}
        zhipin_data = await self._crawl_zhipin(company_name)
        if zhipin_data:
            results["zhipin"] = zhipin_data

        lagou_data = await self._crawl_lagou(company_name)
        if lagou_data:
            results["lagou"] = lagou_data

        liepin_data = await self._crawl_liepin(company_name)
        if liepin_data:
            results["liepin"] = liepin_data

        jobs = self._merge_jobs(results)
        salary_stats = self._calculate_salary_stats(jobs)

        return {
            "company_name": company_name,
            "jobs": jobs,
            "total_positions": len(jobs),
            "salary_stats": salary_stats,
        }

    async def _crawl_zhipin(self, company_name: str) -> Optional[List[dict]]:
        try:
            url = f"https://www.zhipin.com/web/geek/job?query=&city=101010100&brandInfo={quote(company_name)}"
            html = await self._fetch_page(url, wait_selector=".job-list-box", wait_timeout=10000)
            if not html:
                return None

            soup = self._parse_html(html)
            job_items = soup.select(".job-card-wrapper, .job-card-left, .search-job-result .job-list li")
            if not job_items:
                return None

            jobs = []
            for item in job_items:
                title_el = item.select_one(".job-name .name, .job-title, .name h3")
                salary_el = item.select_one(".job-name .salary, .salary, .red")
                location_el = item.select_one(".job-area, .job-city, .area")
                tags_el = item.select_one(".tag-list, .job-tags")
                dept_el = item.select_one(".company-info .company-text .name, .info-brand")

                job = {
                    "title": title_el.get_text(strip=True) if title_el else None,
                    "salary_range": salary_el.get_text(strip=True) if salary_el else None,
                    "location": location_el.get_text(strip=True) if location_el else None,
                    "requirements": [tag.get_text(strip=True) for tag in tags_el.select("li")] if tags_el else [],
                    "department": dept_el.get_text(strip=True) if dept_el else None,
                    "source": "zhipin",
                }
                if job["title"]:
                    jobs.append(job)

            return jobs if jobs else None
        except Exception as e:
            logger.warning(f"zhipin crawl failed: {e}")
            return None

    async def _crawl_lagou(self, company_name: str) -> Optional[List[dict]]:
        try:
            url = f"https://www.lagou.com/zhaopin/{quote(company_name)}/"
            html = await self._fetch_page(url, wait_timeout=10000)
            if not html:
                return None

            soup = self._parse_html(html)
            job_items = soup.select(".position-list .item, .list-content .item, .con_list_item")
            if not job_items:
                return None

            jobs = []
            for item in job_items:
                title_el = item.select_one(".position-name, .p-top a")
                salary_el = item.select_one(".salary, .money")
                location_el = item.select_one(".city, .industry")
                tags_els = item.select(".labels .label, .p-bot span")

                job = {
                    "title": title_el.get_text(strip=True) if title_el else None,
                    "salary_range": salary_el.get_text(strip=True) if salary_el else None,
                    "location": location_el.get_text(strip=True) if location_el else None,
                    "requirements": [tag.get_text(strip=True) for tag in tags_els] if tags_els else [],
                    "department": None,
                    "source": "lagou",
                }
                if job["title"]:
                    jobs.append(job)

            return jobs if jobs else None
        except Exception as e:
            logger.warning(f"lagou crawl failed: {e}")
            return None

    async def _crawl_liepin(self, company_name: str) -> Optional[List[dict]]:
        try:
            url = f"https://www.liepin.com/zhaopin/?compKind={quote(company_name)}"
            html = await self._fetch_page(url, wait_timeout=10000)
            if not html:
                return None

            soup = self._parse_html(html)
            job_items = soup.select(".job-detail-box, .sojob-item-main, .job-info")
            if not job_items:
                return None

            jobs = []
            for item in job_items:
                title_el = item.select_one(".job-title, .ellipsis-1 a")
                salary_el = item.select_one(".job-salary, .text-warning")
                location_el = item.select_one(".job-area, .area")
                tags_els = item.select(".job-labels span, .labels span")

                job = {
                    "title": title_el.get_text(strip=True) if title_el else None,
                    "salary_range": salary_el.get_text(strip=True) if salary_el else None,
                    "location": location_el.get_text(strip=True) if location_el else None,
                    "requirements": [tag.get_text(strip=True) for tag in tags_els] if tags_els else [],
                    "department": None,
                    "source": "liepin",
                }
                if job["title"]:
                    jobs.append(job)

            return jobs if jobs else None
        except Exception as e:
            logger.warning(f"liepin crawl failed: {e}")
            return None

    def _merge_jobs(self, results: dict) -> List[dict]:
        all_jobs = []
        for source_name, jobs in results.items():
            if not jobs:
                continue
            for job in jobs:
                all_jobs.append(job)
        return all_jobs

    def _parse_salary(self, salary_range: str) -> Optional[tuple]:
        if not salary_range:
            return None

        pattern = r"([\d.]+)[kK万]?\s*[-–—]\s*([\d.]+)[kK万]?"
        match = re.search(pattern, salary_range)
        if match:
            low = float(match.group(1))
            high = float(match.group(2))
            if "万" in salary_range:
                low = low * 10
                high = high * 10
            return (low, high)
        return None

    def _calculate_salary_stats(self, jobs: List[dict]) -> dict:
        salaries = []
        for job in jobs:
            parsed = self._parse_salary(job.get("salary_range", ""))
            if parsed:
                salaries.append(parsed)

        if not salaries:
            return {
                "avg_min": None,
                "avg_max": None,
                "overall_avg": None,
                "salary_distribution": {},
            }

        min_salaries = [s[0] for s in salaries]
        max_salaries = [s[1] for s in salaries]
        avg_min = sum(min_salaries) / len(min_salaries)
        avg_max = sum(max_salaries) / len(max_salaries)

        ranges = {"0-10K": 0, "10-20K": 0, "20-30K": 0, "30-50K": 0, "50K+": 0}
        for low, high in salaries:
            mid = (low + high) / 2
            if mid < 10:
                ranges["0-10K"] += 1
            elif mid < 20:
                ranges["10-20K"] += 1
            elif mid < 30:
                ranges["20-30K"] += 1
            elif mid < 50:
                ranges["30-50K"] += 1
            else:
                ranges["50K+"] += 1

        return {
            "avg_min": round(avg_min, 1),
            "avg_max": round(avg_max, 1),
            "overall_avg": round((avg_min + avg_max) / 2, 1),
            "salary_distribution": ranges,
        }
