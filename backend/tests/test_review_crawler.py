import pytest
from unittest.mock import AsyncMock, patch

from app.crawlers.review_crawler import ReviewCrawler


@pytest.fixture
def crawler():
    return ReviewCrawler()


def test_parse_rating_valid(crawler):
    assert crawler._parse_rating("4.5") == 4.5
    assert crawler._parse_rating("3") == 3.0


def test_parse_rating_invalid(crawler):
    assert crawler._parse_rating("N/A") is None
    assert crawler._parse_rating(None) is None
    assert crawler._parse_rating("") is None


def test_normalize_ratings_5_scale(crawler):
    reviews = [
        {"rating": 4.0, "original_scale": 5, "source": "kanzhun"},
    ]
    result = crawler._normalize_ratings(reviews)
    assert result[0]["normalized_rating"] == 4.0


def test_normalize_ratings_10_scale(crawler):
    reviews = [
        {"rating": 8.0, "original_scale": 10, "source": "maimai"},
    ]
    result = crawler._normalize_ratings(reviews)
    assert result[0]["normalized_rating"] == 4.0


def test_normalize_ratings_none(crawler):
    reviews = [
        {"rating": None, "original_scale": 5, "source": "kanzhun"},
    ]
    result = crawler._normalize_ratings(reviews)
    assert result[0]["normalized_rating"] is None


def test_calculate_review_stats(crawler):
    reviews = [
        {"normalized_rating": 4.0},
        {"normalized_rating": 3.5},
        {"normalized_rating": 5.0},
    ]
    stats = crawler._calculate_review_stats(reviews)

    assert stats["avg_rating"] == 4.2
    assert stats["total_with_rating"] == 3


def test_calculate_review_stats_empty(crawler):
    stats = crawler._calculate_review_stats([])
    assert stats["avg_rating"] is None


def test_merge_reviews(crawler):
    results = {
        "kanzhun": [{"rating": 4.0, "source": "kanzhun"}],
        "maimai": [{"rating": 8.0, "source": "maimai"}],
    }
    merged = crawler._merge_reviews(results)
    assert len(merged) == 2


@pytest.mark.asyncio
async def test_crawl_with_results(crawler):
    kanzhun_reviews = [
        {"rating": 4.0, "content": "不错", "source": "kanzhun", "original_scale": 5},
    ]

    with patch.object(crawler, "_crawl_kanzhun", new_callable=AsyncMock, return_value=kanzhun_reviews), \
         patch.object(crawler, "_crawl_maimai", new_callable=AsyncMock, return_value=None), \
         patch.object(crawler, "_crawl_zhihu", new_callable=AsyncMock, return_value=None):
        result = await crawler.crawl("测试公司")

    assert result["company_name"] == "测试公司"
    assert result["total_reviews"] >= 1
    assert "stats" in result


@pytest.mark.asyncio
async def test_crawl_with_no_results(crawler):
    with patch.object(crawler, "_crawl_kanzhun", new_callable=AsyncMock, return_value=None), \
         patch.object(crawler, "_crawl_maimai", new_callable=AsyncMock, return_value=None), \
         patch.object(crawler, "_crawl_zhihu", new_callable=AsyncMock, return_value=None):
        result = await crawler.crawl("测试公司")

    assert result["company_name"] == "测试公司"
    assert result["total_reviews"] == 0
