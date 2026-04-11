from typing import Optional, List

from app.crawlers.base import BaseCrawler


class ReviewCrawler(BaseCrawler):
    async def crawl(self, company_name: str) -> dict:
        results = {}
        kanzhun_data = await self._crawl_kanzhun(company_name)
        if kanzhun_data:
            results["kanzhun"] = kanzhun_data

        maimai_data = await self._crawl_maimai(company_name)
        if maimai_data:
            results["maimai"] = maimai_data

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
        html = await self._fetch(
            f"https://www.kanzhun.com/company/{company_name}/review/"
        )
        if not html:
            return None

        soup = self._parse_html(html)
        review_items = soup.select(".review-item")
        if not review_items:
            return None

        reviews = []
        for item in review_items:
            rating_el = item.select_one(".score")
            content_el = item.select_one(".review-content")
            title_el = item.select_one(".job-title")
            date_el = item.select_one(".date")
            pros_el = item.select_one(".pros")
            cons_el = item.select_one(".cons")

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
            reviews.append(review)

        return reviews if reviews else None

    async def _crawl_maimai(self, company_name: str) -> Optional[List[dict]]:
        html = await self._fetch(
            f"https://maimai.cn/company/{company_name}/reviews"
        )
        if not html:
            return None

        soup = self._parse_html(html)
        review_items = soup.select(".review-card")
        if not review_items:
            return None

        reviews = []
        for item in review_items:
            rating_el = item.select_one(".rating")
            content_el = item.select_one(".content")
            title_el = item.select_one(".user-title")
            date_el = item.select_one(".time")
            pros_el = item.select_one(".advantage")
            cons_el = item.select_one(".disadvantage")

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
            reviews.append(review)

        return reviews if reviews else None

    def _parse_rating(self, rating_text: Optional[str]) -> Optional[float]:
        if not rating_text:
            return None
        try:
            return float(rating_text.strip())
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
