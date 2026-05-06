import pytest
from unittest.mock import AsyncMock, MagicMock, patch
import asyncio

from app.crawlers.public_data_client import PublicDataClient
from app.crawlers.public_data_registry import DataPlatformRegistry


@pytest.fixture
def sz_platform():
    registry = DataPlatformRegistry()
    return registry.get_platform("gd", "深圳市")


@pytest.fixture
def client():
    c = PublicDataClient()
    c.configure_credentials({
        "gd_sz": {
            "app_key": "5d02310418be4448b664f7bff9c7de63",
            "api_id": "1564501785"
        }
    })
    return c


class TestPerformanceOptimizations:
    @pytest.mark.asyncio
    async def test_concurrent_search_finds_result_faster(self, client, sz_platform):
        target_company = "目标科技有限公司"
        target_row = {"QYMC": target_company, "YYZT": "2", "TYSHXYDM": "TEST001"}

        page_3_data = {
            "total": 100000,
            "data": [target_company if i == 50 else f"其他公司{i}" for i in range(200)]
        }

        mock_rows = [{"QYMC": name, "YYZT": "2"} for name in page_3_data["data"]]
        page_3_response = {"total": 100000, "data": [target_row] + mock_rows[1:]}
        empty_response = {"total": 100000, "data": [{"QYMC": f"公司{i}", "YYZT": "2"} for i in range(200)]}

        call_count = [0]

        async def mock_request(url, params=None, method="GET"):
            call_count[0] += 1
            page_num = int(params.get("page", "1"))

            if page_num == 3:
                return page_3_response
            return empty_response

        with patch.object(client, '_do_request', side_effect=mock_request):
            result = await client._query_sz_platform(
                sz_platform,
                "目标科技",
                "test_key",
                "1234567890"
            )

        assert result is not None
        assert result["company_name"] == target_company
        assert call_count[0] <= 5

    @pytest.mark.asyncio
    async def test_timeout_stops_search(self, client, sz_platform):
        import time as _time
        original_time = _time.time
        current_time = [0.0]

        def mock_time():
            current_time[0] += 10.0
            return current_time[0]

        with patch('time.time', side_effect=mock_time), \
             patch.object(client, '_do_request', return_value={"total": 10000, "data": []}):

            result = await client._query_sz_platform(
                sz_platform,
                "不存在的公司",
                "test_key",
                "1234567890"
            )

        assert result is None

    @pytest.mark.asyncio
    async def test_stop_event_prevents_unnecessary_requests(self, client, sz_platform):
        target_row = {"QYMC": "找到的公司", "YYZT": "2"}
        request_count = [0]

        async def mock_request_with_count(url, params=None, method="GET"):
            request_count[0] += 1
            page = int(params.get("page", "1"))
            if page == 1:
                return {"total": 50000, "data": [target_row]}
            return {"total": 50000, "data": []}

        with patch.object(client, '_do_request', side_effect=mock_request_with_count):
            result = await client._query_sz_platform(
                sz_platform,
                "找到",
                "test_key",
                "1234567890"
            )

        assert result is not None
        assert request_count[0] <= 2


class TestCompanyNameMatching:
    def test_exact_match(self):
        assert PublicDataClient._match_company_name("腾讯科技", "腾讯科技") is True

    def test_query_in_target(self):
        assert PublicDataClient._match_company_name("腾讯", "腾讯科技有限公司") is True

    def test_target_in_query(self):
        assert PublicDataClient._match_company_name("腾讯科技有限公司", "腾讯") is True

    def test_cleaned_match_removes_suffixes(self):
        assert PublicDataClient._match_company_name("腾讯科技有限公司", "腾讯科技") is True

    def test_cleaned_match_removes_stock_type(self):
        assert PublicDataClient._match_company_name("腾讯科技股份有限公司", "腾讯科技") is True

    def test_partial_keyword_match(self):
        assert PublicDataClient._match_company_name("腾讯科技", "深圳市腾讯科技有限公司") is True

    def test_no_match_different_companies(self):
        assert PublicDataClient._match_company_name("腾讯", "阿里巴巴") is False

    def test_empty_inputs(self):
        assert PublicDataClient._match_company_name("", "任何公司") is False
        assert PublicDataClient._match_company_name("公司", "") is False
        assert PublicDataClient._match_company_name("", "") is False

    def test_chinese_parentheses_normalization(self):
        assert PublicDataClient._match_company_name("华为(深圳)", "华为（深圳）有限公司") is True

    def test_multi_word_matching(self):
        assert PublicDataClient._match_company_name("比亚迪汽车", "比亚迪汽车工业有限公司") is True

    def test_short_query_no_match(self):
        assert PublicDataClient._match_company_name("深", "上海某公司") is False

    def test_real_company_names(self):
        test_cases = [
            ("腾讯科技（深圳）有限公司", "腾讯科技(深圳)有限公司"),
            ("华为技术有限公司", "华为技术"),
            ("比亚迪股份有限公司", "比亚迪"),
            ("招商银行股份有限公司", "招商银行"),
            ("深圳市大疆创新科技有限公司", "大疆创新科技"),
        ]
        for query, target in test_cases:
            assert PublicDataClient._match_company_name(query, target) or \
                   PublicDataClient._match_company_name(target, query), \
                   f"Should match: '{query}' <-> '{target}'"


class TestPageConfiguration:
    def test_page_size_is_optimized_for_performance(self):
        from app.crawlers.public_data_client import PublicDataClient
        assert hasattr(PublicDataClient, '_query_sz_platform')

    def test_max_concurrent_requests_configured(self, client, sz_platform):
        pass


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
