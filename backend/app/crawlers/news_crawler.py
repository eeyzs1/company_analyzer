from typing import Optional, List
import re

from app.crawlers.base import BaseCrawler


NEGATIVE_KEYWORDS = [
    "裁员", "倒闭", "破产", "欠薪", "违法", "处罚", "诉讼", "亏损",
    "降薪", "拖欠", "投诉", "纠纷", "违规", "欺诈", "跑路",
]

POSITIVE_KEYWORDS = [
    "融资", "上市", "增长", "获奖", "创新", "突破", "领先", "合作",
    "扩张", "晋升", "发展", "优秀", "认可", "投资", "成功",
]


class NewsCrawler(BaseCrawler):
    async def crawl(self, company_name: str) -> dict:
        results = {}
        baidu_data = await self._crawl_baidu_news(company_name)
        if baidu_data:
            results["baidu_news"] = baidu_data

        sogou_data = await self._crawl_sogou_news(company_name)
        if sogou_data:
            results["sogou_news"] = sogou_data

        articles = self._merge_articles(results)
        for article in articles:
            article["sentiment"] = self._classify_sentiment(article.get("title", "") + " " + article.get("snippet", ""))

        return {
            "company_name": company_name,
            "articles": articles,
            "total_count": len(articles),
            "sentiment_summary": self._summarize_sentiment(articles),
        }

    async def _crawl_baidu_news(self, company_name: str, max_pages: int = 3) -> Optional[List[dict]]:
        all_articles = []
        for page in range(max_pages):
            pn = page * 10
            html = await self._fetch(
                "https://news.baidu.com/ns",
                params={"word": company_name, "pn": str(pn)},
            )
            if not html:
                break

            soup = self._parse_html(html)
            items = soup.select(".result")
            if not items:
                break

            for item in items:
                title_el = item.select_one("h3 a")
                source_el = item.select_one(".c-color-gray")
                snippet_el = item.select_one(".c-span-last")
                date_el = item.select_one(".c-color-gray2")

                article = {
                    "title": title_el.get_text(strip=True) if title_el else None,
                    "source": source_el.get_text(strip=True) if source_el else None,
                    "date": date_el.get_text(strip=True) if date_el else None,
                    "snippet": snippet_el.get_text(strip=True) if snippet_el else None,
                    "url": title_el.get("href") if title_el else None,
                }
                if article["title"]:
                    all_articles.append(article)

        return all_articles if all_articles else None

    async def _crawl_sogou_news(self, company_name: str, max_pages: int = 2) -> Optional[List[dict]]:
        all_articles = []
        for page in range(1, max_pages + 1):
            html = await self._fetch(
                "https://news.sogou.com/news",
                params={"query": company_name, "page": str(page)},
            )
            if not html:
                break

            soup = self._parse_html(html)
            items = soup.select(".news-list li")
            if not items:
                break

            for item in items:
                title_el = item.select_one("h3 a")
                source_el = item.select_one(".news-from")
                snippet_el = item.select_one("p.txt")

                article = {
                    "title": title_el.get_text(strip=True) if title_el else None,
                    "source": source_el.get_text(strip=True) if source_el else None,
                    "date": None,
                    "snippet": snippet_el.get_text(strip=True) if snippet_el else None,
                    "url": title_el.get("href") if title_el else None,
                }
                if article["title"]:
                    all_articles.append(article)

        return all_articles if all_articles else None

    def _classify_sentiment(self, text: str) -> str:
        if not text:
            return "neutral"

        text_lower = text.lower()
        neg_count = sum(1 for kw in NEGATIVE_KEYWORDS if kw in text_lower)
        pos_count = sum(1 for kw in POSITIVE_KEYWORDS if kw in text_lower)

        if neg_count > pos_count:
            return "negative"
        elif pos_count > neg_count:
            return "positive"
        return "neutral"

    def _merge_articles(self, results: dict) -> List[dict]:
        all_articles = []
        seen_titles = set()

        for source_name, articles in results.items():
            if not articles:
                continue
            for article in articles:
                title = article.get("title", "")
                if title and title not in seen_titles:
                    seen_titles.add(title)
                    article["crawl_source"] = source_name
                    all_articles.append(article)

        return all_articles

    def _summarize_sentiment(self, articles: List[dict]) -> dict:
        summary = {"positive": 0, "neutral": 0, "negative": 0}
        for article in articles:
            sentiment = article.get("sentiment", "neutral")
            summary[sentiment] = summary.get(sentiment, 0) + 1
        return summary
