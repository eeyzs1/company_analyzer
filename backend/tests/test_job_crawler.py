import pytest
from unittest.mock import AsyncMock, patch

from app.crawlers.job_crawler import JobCrawler


@pytest.fixture
def crawler():
    return JobCrawler()


def test_parse_salary_k_format(crawler):
    result = crawler._parse_salary("15K-25K")
    assert result == (15, 25)


def test_parse_salary_wan_format(crawler):
    result = crawler._parse_salary("1.5万-2.5万")
    assert result == (15.0, 25.0)


def test_parse_salary_invalid(crawler):
    assert crawler._parse_salary("面议") is None
    assert crawler._parse_salary("") is None


def test_calculate_salary_stats(crawler):
    jobs = [
        {"salary_range": "15K-25K"},
        {"salary_range": "20K-30K"},
        {"salary_range": "10K-15K"},
    ]
    stats = crawler._calculate_salary_stats(jobs)

    assert stats["avg_min"] == 15.0
    assert stats["avg_max"] == 23.3
    assert stats["overall_avg"] is not None
    assert stats["salary_distribution"]["20-30K"] == 2


def test_calculate_salary_stats_empty(crawler):
    stats = crawler._calculate_salary_stats([])
    assert stats["avg_min"] is None
    assert stats["avg_max"] is None


def test_merge_jobs(crawler):
    results = {
        "zhipin": [
            {"title": "Python开发", "salary_range": "15K-25K", "source": "zhipin"},
        ],
        "lagou": [
            {"title": "Java开发", "salary_range": "20K-35K", "source": "lagou"},
        ],
    }
    merged = crawler._merge_jobs(results)
    assert len(merged) == 2


@pytest.mark.asyncio
async def test_crawl_with_results(crawler):
    zhipin_html = '<html><div class="job-list-box"><div class="job-card-wrapper"><div class="job-name"><span class="name">Python开发</span><span class="salary">15K-25K</span></div><span class="job-area">北京</span><ul class="tag-list"><li>3-5年</li></ul><div class="company-info"><div class="company-text"><span class="name">技术部</span></div></div></div></div></html>'

    with patch.object(crawler, "_fetch_page", new_callable=AsyncMock) as mock_fetch:
        mock_fetch.side_effect = [zhipin_html, None, None]
        result = await crawler.crawl("测试公司")

    assert result["company_name"] == "测试公司"
    assert result["total_positions"] >= 1
    assert "salary_stats" in result


@pytest.mark.asyncio
async def test_crawl_with_no_results(crawler):
    with patch.object(crawler, "_fetch_page", new_callable=AsyncMock) as mock_fetch:
        mock_fetch.side_effect = [None, None, None]
        result = await crawler.crawl("测试公司")

    assert result["company_name"] == "测试公司"
    assert result["total_positions"] == 0
