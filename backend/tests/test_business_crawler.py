import pytest
from unittest.mock import AsyncMock, patch

from app.crawlers.business_crawler import BusinessCrawler


@pytest.fixture
def crawler():
    return BusinessCrawler()


@pytest.mark.asyncio
async def test_crawl_returns_merged_results(crawler):
    tianyancha_html = '<html><span class="legal-person-name">张三</span><span class="reg-capital">1000万</span><span class="found-date">2020-01-01</span><span class="business-scope">软件开发</span><span class="oper-status">在营</span></html>'
    qichacha_html = '<html><span class="legal-person">李四</span><span class="capital">2000万</span><span class="establish-date">2019-06-15</span><span class="scope">技术咨询</span><span class="status">存续</span></html>'

    with patch.object(crawler, "_fetch", new_callable=AsyncMock) as mock_fetch:
        mock_fetch.side_effect = [tianyancha_html, qichacha_html]
        result = await crawler.crawl("测试公司")

    assert result["company_name"] == "测试公司"
    assert result["legal_representative"] == "张三"
    assert result["registered_capital"] == "1000万"
    assert result["founded_date"] == "2020-01-01"
    assert result["business_scope"] == "软件开发"
    assert result["operating_status"] == "在营"
    assert "tianyancha" in result["sources"]


@pytest.mark.asyncio
async def test_crawl_with_partial_failure(crawler):
    tianyancha_html = '<html><span class="legal-person-name">张三</span></html>'

    with patch.object(crawler, "_fetch", new_callable=AsyncMock) as mock_fetch:
        mock_fetch.side_effect = [tianyancha_html, None]
        result = await crawler.crawl("测试公司")

    assert result["company_name"] == "测试公司"
    assert result["legal_representative"] == "张三"
    assert "tianyancha" in result["sources"]
    assert "qichacha" not in result["sources"]


@pytest.mark.asyncio
async def test_crawl_with_all_failure(crawler):
    with patch.object(crawler, "_fetch", new_callable=AsyncMock) as mock_fetch:
        mock_fetch.side_effect = [None, None]
        result = await crawler.crawl("测试公司")

    assert result["company_name"] == "测试公司"
    assert result["legal_representative"] is None
    assert result["sources"] == []


@pytest.mark.asyncio
async def test_merge_results_prefers_first_source(crawler):
    results = {
        "tianyancha": {
            "source": "tianyancha",
            "company_name": "公司A",
            "legal_representative": "张三",
            "registered_capital": None,
        },
        "qichacha": {
            "source": "qichacha",
            "company_name": "公司A",
            "legal_representative": "李四",
            "registered_capital": "2000万",
        },
    }
    merged = crawler._merge_results(results)

    assert merged["legal_representative"] == "张三"
    assert merged["registered_capital"] == "2000万"
