import pytest
from unittest.mock import AsyncMock, patch

from app.crawlers.business_crawler import BusinessCrawler


@pytest.fixture
def crawler():
    return BusinessCrawler()


@pytest.mark.asyncio
async def test_crawl_returns_merged_results(crawler):
    aiqicha_data = {
        "source": "aiqicha",
        "company_name": "测试公司",
        "legal_representative": "张三",
        "registered_capital": "1000万",
        "founded_date": "2020-01-01",
        "business_scope": "软件开发",
        "operating_status": "在营",
    }
    tianyancha_data = {
        "source": "tianyancha",
        "company_name": "测试公司",
    }
    qichacha_data = {
        "source": "qichacha",
        "company_name": "测试公司",
    }

    with patch.object(crawler, "_crawl_aiqicha", new_callable=AsyncMock, return_value=aiqicha_data), \
         patch.object(crawler, "_crawl_tianyancha", new_callable=AsyncMock, return_value=tianyancha_data), \
         patch.object(crawler, "_crawl_qichacha", new_callable=AsyncMock, return_value=qichacha_data):
        result = await crawler.crawl("测试公司")

    assert result["company_name"] == "测试公司"
    assert result["legal_representative"] == "张三"
    assert result["registered_capital"] == "1000万"
    assert result["founded_date"] == "2020-01-01"
    assert result["business_scope"] == "软件开发"
    assert result["operating_status"] == "在营"
    assert "aiqicha" in result["sources"]


@pytest.mark.asyncio
async def test_crawl_with_partial_failure(crawler):
    aiqicha_data = {
        "source": "aiqicha",
        "company_name": "测试公司",
        "legal_representative": "张三",
    }

    with patch.object(crawler, "_crawl_aiqicha", new_callable=AsyncMock, return_value=aiqicha_data), \
         patch.object(crawler, "_crawl_tianyancha", new_callable=AsyncMock, return_value=None), \
         patch.object(crawler, "_crawl_qichacha", new_callable=AsyncMock, return_value=None):
        result = await crawler.crawl("测试公司")

    assert result["company_name"] == "测试公司"
    assert result["legal_representative"] == "张三"
    assert "aiqicha" in result["sources"]
    assert "tianyancha" not in result["sources"]


@pytest.mark.asyncio
async def test_crawl_with_all_failure(crawler):
    with patch.object(crawler, "_crawl_aiqicha", new_callable=AsyncMock, return_value=None), \
         patch.object(crawler, "_crawl_tianyancha", new_callable=AsyncMock, return_value=None), \
         patch.object(crawler, "_crawl_qichacha", new_callable=AsyncMock, return_value=None):
        result = await crawler.crawl("测试公司")

    assert result["company_name"] == "测试公司"
    assert result["legal_representative"] is None
    assert result["sources"] == []


@pytest.mark.asyncio
async def test_merge_results_prefers_first_source(crawler):
    results = {
        "aiqicha": {
            "source": "aiqicha",
            "company_name": "公司A",
            "legal_representative": "张三",
            "registered_capital": None,
        },
        "tianyancha": {
            "source": "tianyancha",
            "company_name": "公司A",
            "legal_representative": "李四",
            "registered_capital": "2000万",
        },
    }
    merged = crawler._merge_results(results)

    assert merged["legal_representative"] == "张三"
    assert merged["registered_capital"] == "2000万"
