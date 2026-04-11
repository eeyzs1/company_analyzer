import logging
from typing import Optional, List
from urllib.parse import quote

from app.crawlers.base import BaseCrawler

logger = logging.getLogger(__name__)


class ReviewCrawler(BaseCrawler):
    async def crawl(self, company_name: str) -> dict:
        results = {}
        kanzhun_data = await self._crawl_kanzhun(company_name)
        if kanzhun_data:
            results["kanzhun"] = kanzhun_data

        maimai_data = await self._crawl_maimai(company_name)
        if maimai_data:
            results["maimai"] = maimai_data

        zhihu_data = await self._crawl_zhihu(company_name)
        if zhihu_data:
            results["zhihu"] = zhihu_data

        reviews = self._merge_reviews(results)
        normalized = self._normalize_ratings(reviews)
        stats = self._calculate_review_stats(normalized)

        return {
            "company_name": company_name,
            "reviews": normalized,
            "total_reviews": len(normalized),
            "stats": stats,
        }

    async def _crawl_kanzhun(self, company_name: str) -> Optional[List[dict]]:
        try:
            url = f"https://www.kanzhun.com/search/?query={quote(company_name)}&type=company"
            html = await self._fetch_page(url, wait_timeout=10000)
            if not html:
                return None

            soup = self._parse_html(html)
            first_company = soup.select_one(".company-item a, .search-result a, a[href*='/company/']")
            if first_company and first_company.get("href"):
                href = first_company.get("href")
                if href.startswith("/"):
                    detail_url = f"https://www.kanzhun.com{href}"
                else:
                    detail_url = href

                detail_html = await self._fetch_page(detail_url, wait_timeout=10000)
                if detail_html:
                    return self._parse_kanzhun_detail(self._parse_html(detail_html), company_name)

            return self._parse_kanzhun_search(soup, company_name)
        except Exception as e:
            logger.warning(f"kanzhun crawl failed: {e}")
            return None

    def _parse_kanzhun_detail(self, soup, company_name: str) -> List[dict]:
        reviews = []
        for item in soup.select(".review-item, .comment-item, [class*='review'], [class*='comment']"):
            rating_el = item.select_one(".score, .rating, [class*='score'], [class*='star']")
            content_el = item.select_one(".review-content, .comment-content, [class*='content']")
            title_el = item.select_one(".job-title, .user-info, [class*='title']")
            date_el = item.select_one(".date, .time, [class*='date']")
            pros_el = item.select_one(".pros, .advantage, [class*='pros']")
            cons_el = item.select_one(".cons, .disadvantage, [class*='cons']")

            review = {
                "rating": self._parse_rating(rating_el.get_text(strip=True) if rating_el else None),
                "content": content_el.get_text(strip=True) if content_el else None,
                "job_title": title_el.get_text(strip=True) if title_el else None,
                "date": date_el.get_text(strip=True) if date_el else None,
                "pros": pros_el.get_text(strip=True) if pros_el else None,
                "cons": cons_el.get_text(strip=True) if cons_el else None,
                "source": "kanzhun",
                "original_scale": 5,
            }
            if review["content"] or review["rating"]:
                reviews.append(review)

        return reviews if reviews else None

    def _parse_kanzhun_search(self, soup, company_name: str) -> Optional[List[dict]]:
        reviews = []
        for item in soup.select(".company-item, .search-result-item, [class*='company']"):
            content_el = item.select_one(".desc, .description, [class*='desc']")
            rating_el = item.select_one(".score, .rating, [class*='star']")

            review = {
                "rating": self._parse_rating(rating_el.get_text(strip=True) if rating_el else None),
                "content": content_el.get_text(strip=True) if content_el else None,
                "job_title": None,
                "date": None,
                "pros": None,
                "cons": None,
                "source": "kanzhun",
                "original_scale": 5,
            }
            if review["content"] or review["rating"]:
                reviews.append(review)

        return reviews if reviews else None

    async def _crawl_maimai(self, company_name: str) -> Optional[List[dict]]:
        try:
            url = f"https://maimai.cn/search?query={quote(company_name)}"
            html = await self._fetch_page(url, wait_timeout=10000)
            if not html:
                return None

            soup = self._parse_html(html)
            reviews = []

            for item in soup.select(".review-card, .comment-card, [class*='review'], [class*='feed']"):
                rating_el = item.select_one(".rating, [class*='rating'], [class*='star']")
                content_el = item.select_one(".content, .text, [class*='content']")
                title_el = item.select_one(".user-title, .name, [class*='name']")
                date_el = item.select_one(".time, .date, [class*='time']")
                pros_el = item.select_one(".advantage, [class*='advantage']")
                cons_el = item.select_one(".disadvantage, [class*='disadvantage']")

                review = {
                    "rating": self._parse_rating(rating_el.get_text(strip=True) if rating_el else None),
                    "content": content_el.get_text(strip=True) if content_el else None,
                    "job_title": title_el.get_text(strip=True) if title_el else None,
                    "date": date_el.get_text(strip=True) if date_el else None,
                    "pros": pros_el.get_text(strip=True) if pros_el else None,
                    "cons": cons_el.get_text(strip=True) if cons_el else None,
                    "source": "maimai",
                    "original_scale": 10,
                }
                if review["content"] or review["rating"]:
                    reviews.append(review)

            return reviews if reviews else None
        except Exception as e:
            logger.warning(f"maimai crawl failed: {e}")
            return None

    async def _crawl_zhihu(self, company_name: str) -> Optional[List[dict]]:
        try:
            url = f"https://www.zhihu.com/search?type=content&q={quote(company_name)}+公司+工作体验"
            html = await self._fetch_page(url, wait_timeout=10000)
            if not html:
                return None

            soup = self._parse_html(html)
            reviews = []

            for item in soup.select(".SearchResult-Card, .List-item, [class*='Card']"):
                content_el = item.select_one(".content, .RichContent-inner, [class*='excerpt']")
                title_el = item.select_one(".Title, h2, [class*='title']")
                author_el = item.select_one(".AuthorInfo-name, .UserLink-link, [class*='author']")

                review = {
                    "rating": None,
                    "content": content_el.get_text(strip=True) if content_el else None,
                    "job_title": author_el.get_text(strip=True) if author_el else None,
                    "date": None,
                    "pros": None,
                    "cons": None,
                    "source": "zhihu",
                    "original_scale": 5,
                }
                if review["content"] and len(review["content"]) > 10:
                    reviews.append(review)

            return reviews if reviews else None
        except Exception as e:
            logger.warning(f"zhihu crawl failed: {e}")
            return None

    def _parse_rating(self, rating_text: Optional[str]) -> Optional[float]:
        if not rating_text:
            return None
        try:
            cleaned = rating_text.strip().replace("分", "").replace("星", "")
            return float(cleaned)
        except (ValueError, TypeError):
            return None

    def _normalize_ratings(self, reviews: List[dict]) -> List[dict]:
        for review in reviews:
            rating = review.get("rating")
            scale = review.get("original_scale", 5)
            if rating is not None and scale != 5:
                review["normalized_rating"] = round(rating * 5 / scale, 1)
            elif rating is not None:
                review["normalized_rating"] = rating
            else:
                review["normalized_rating"] = None
        return reviews

    def _merge_reviews(self, results: dict) -> List[dict]:
        all_reviews = []
        for source_name, reviews in results.items():
            if not reviews:
                continue
            all_reviews.extend(reviews)
        return all_reviews

    def _calculate_review_stats(self, reviews: List[dict]) -> dict:
        ratings = [r["normalized_rating"] for r in reviews if r.get("normalized_rating") is not None]

        if not ratings:
            return {
                "avg_rating": None,
                "rating_distribution": {},
                "total_with_rating": 0,
            }

        avg = sum(ratings) / len(ratings)
        distribution = {"1": 0, "2": 0, "3": 0, "4": 0, "5": 0}
        for r in ratings:
            bucket = str(min(5, max(1, round(r))))
            distribution[bucket] += 1

        return {
            "avg_rating": round(avg, 1),
            "rating_distribution": distribution,
            "total_with_rating": len(ratings),
        }
