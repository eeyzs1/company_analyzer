import pytest
from unittest.mock import AsyncMock, patch

from app.crawlers.news_crawler import NewsCrawler


@pytest.fixture
def crawler():
    return NewsCrawler()


def test_classify_sentiment_negative(crawler):
    assert crawler._classify_sentiment("公司裁员千人，员工维权") == "negative"


def test_classify_sentiment_positive(crawler):
    assert crawler._classify_sentiment("公司获得亿元融资，发展迅速") == "positive"


def test_classify_sentiment_neutral(crawler):
    assert crawler._classify_sentiment("公司发布季度报告") == "neutral"


def test_classify_sentiment_empty(crawler):
    assert crawler._classify_sentiment("") == "neutral"


def test_merge_articles_deduplicates(crawler):
    results = {
        "baidu_news": [
            {"title": "公司A融资", "source": "百度", "snippet": "test"},
            {"title": "公司A扩张", "source": "百度", "snippet": "test2"},
        ],
        "sogou_news": [
            {"title": "公司A融资", "source": "搜狗", "snippet": "test"},
            {"title": "公司A上市", "source": "搜狗", "snippet": "test3"},
        ],
    }
    merged = crawler._merge_articles(results)

    assert len(merged) == 3
    titles = [a["title"] for a in merged]
    assert "公司A融资" in titles
    assert "公司A扩张" in titles
    assert "公司A上市" in titles


def test_summarize_sentiment(crawler):
    articles = [
        {"sentiment": "positive"},
        {"sentiment": "positive"},
        {"sentiment": "neutral"},
        {"sentiment": "negative"},
    ]
    summary = crawler._summarize_sentiment(articles)

    assert summary["positive"] == 2
    assert summary["neutral"] == 1
    assert summary["negative"] == 1


@pytest.mark.asyncio
async def test_crawl_with_results(crawler):
    baidu_html = '<html><div class="result"><h3><a href="http://example.com">公司融资成功</a></h3><span class="c-color-gray">百度新闻</span><div class="c-span-last">融资详情</div><span class="c-color-gray2">2024-01-01</span></div></html>'

    with patch.object(crawler, "_fetch_page", new_callable=AsyncMock) as mock_fetch:
        mock_fetch.side_effect = [baidu_html, None, None]
        result = await crawler.crawl("测试公司")

    assert result["company_name"] == "测试公司"
    assert result["total_count"] >= 1
    assert "sentiment_summary" in result


@pytest.mark.asyncio
async def test_crawl_with_no_results(crawler):
    with patch.object(crawler, "_fetch_page", new_callable=AsyncMock) as mock_fetch:
        mock_fetch.side_effect = [None, None, None]
        result = await crawler.crawl("测试公司")

    assert result["company_name"] == "测试公司"
    assert result["total_count"] == 0
