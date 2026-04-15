import pytest
from unittest.mock import AsyncMock, patch

from app.crawlers.business_crawler import BusinessCrawler


@pytest.fixture
def crawler():
    return BusinessCrawler()


@pytest.mark.asyncio
async def test_crawl_uses_public_data_first(crawler):
    public_data = {
        "company_name": "深圳市测试公司",
        "legal_representative": "王五",
        "registered_capital": "5000万",
        "founded_date": "2018-06-01",
        "business_scope": "人工智能技术开发",
        "operating_status": "存续",
        "industry": "软件和信息技术服务业",
        "unified_social_credit_code": "91440300MA5XXXXX",
        "sources": ["gd_sz"],
        "resolved_location": {"province": "广东省", "city": "深圳市", "code": "gd"},
    }

    with patch.object(crawler, "_crawl_public_data", new_callable=AsyncMock, return_value=public_data):
        result = await crawler.crawl("深圳市测试公司")

    assert result["company_name"] == "深圳市测试公司"
    assert result["legal_representative"] == "王五"
    assert result["registered_capital"] == "5000万"
    assert result["data_source_type"] == "public_data"
    assert "gd_sz" in result["sources"]


@pytest.mark.asyncio
async def test_crawl_falls_back_to_scraping_when_no_public_data(crawler):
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

    with patch.object(crawler, "_crawl_public_data", new_callable=AsyncMock, return_value=None), \
         patch.object(crawler, "_crawl_aiqicha", new_callable=AsyncMock, return_value=aiqicha_data), \
         patch.object(crawler, "_crawl_tianyancha", new_callable=AsyncMock, return_value=tianyancha_data), \
         patch.object(crawler, "_crawl_qichacha", new_callable=AsyncMock, return_value=qichacha_data):
        result = await crawler.crawl("测试公司")

    assert result["company_name"] == "测试公司"
    assert result["legal_representative"] == "张三"
    assert result["registered_capital"] == "1000万"
    assert result["data_source_type"] == "web_scraping"
    assert "aiqicha" in result["sources"]


@pytest.mark.asyncio
async def test_crawl_combines_public_data_and_fallback(crawler):
    public_data = {
        "company_name": "深圳市测试公司",
        "registered_capital": "5000万",
        "unified_social_credit_code": "91440300MA5XXXXX",
        "sources": ["gd_sz"],
        "resolved_location": {"province": "广东省", "city": "深圳市", "code": "gd"},
    }

    fallback_data = {
        "company_name": "深圳市测试公司",
        "legal_representative": "张三",
        "business_scope": "软件开发",
        "operating_status": "在营",
        "sources": ["aiqicha"],
    }

    with patch.object(crawler, "_crawl_public_data", new_callable=AsyncMock, return_value=public_data), \
         patch.object(crawler, "_crawl_fallback", new_callable=AsyncMock, return_value=fallback_data):
        result = await crawler.crawl("深圳市测试公司")

    assert result["registered_capital"] == "5000万"
    assert result["legal_representative"] == "张三"
    assert result["data_source_type"] == "public_data+fallback"


@pytest.mark.asyncio
async def test_crawl_with_all_failure(crawler):
    with patch.object(crawler, "_crawl_public_data", new_callable=AsyncMock, return_value=None), \
         patch.object(crawler, "_crawl_aiqicha", new_callable=AsyncMock, return_value=None), \
         patch.object(crawler, "_crawl_tianyancha", new_callable=AsyncMock, return_value=None), \
         patch.object(crawler, "_crawl_qichacha", new_callable=AsyncMock, return_value=None):
        result = await crawler.crawl("测试公司")

    assert result["company_name"] == "测试公司"
    assert result["legal_representative"] is None
    assert result["data_source_type"] == "none"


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


@pytest.mark.asyncio
async def test_merge_all_results_public_data_has_extra_fields(crawler):
    results = {
        "public_data": {
            "company_name": "深圳市测试公司",
            "registered_capital": "5000万",
            "unified_social_credit_code": "91440300MA5XXXXX",
            "registered_address": "深圳市南山区xxx",
            "sources": ["gd_sz"],
            "resolved_location": {"province": "广东省", "city": "深圳市", "code": "gd"},
        },
    }
    merged = crawler._merge_all_results(results, "深圳市测试公司")

    assert merged["unified_social_credit_code"] == "91440300MA5XXXXX"
    assert merged["registered_address"] == "深圳市南山区xxx"
    assert merged["data_source_type"] == "public_data"
    assert "resolved_location" in merged
