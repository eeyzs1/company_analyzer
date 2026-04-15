import pytest
from unittest.mock import AsyncMock, patch, MagicMock

from app.crawlers.search_location_resolver import SearchLocationResolver


@pytest.fixture
def resolver():
    return SearchLocationResolver()


def test_resolve_from_name_still_works(resolver):
    result = resolver.resolve("深圳市腾讯计算机系统有限公司")
    assert result["province"] == "广东省"
    assert result["code"] == "gd"


def test_resolve_async_uses_name_first(resolver):
    result = resolver.resolve("北京字节跳动科技有限公司")
    assert result["province"] == "北京市"
    assert result["code"] == "bj"


@pytest.mark.asyncio
async def test_resolve_async_falls_back_to_search(resolver):
    with patch.object(resolver, "_resolve_via_search", new_callable=AsyncMock) as mock_search:
        mock_search.return_value = {
            "province": "广东省",
            "city": "深圳市",
            "code": "gd",
        }
        result = await resolver.resolve_async("腾讯科技有限公司")

    assert result["province"] == "广东省"
    assert result["code"] == "gd"
    mock_search.assert_called_once()


@pytest.mark.asyncio
async def test_resolve_async_returns_empty_when_all_fail(resolver):
    with patch.object(resolver, "_resolve_via_search", new_callable=AsyncMock, return_value=None):
        result = await resolver.resolve_async("某某有限公司")

    assert result["province"] is None
    assert result["code"] is None


def test_parse_address_to_location_municipality(resolver):
    result = resolver._parse_address_to_location("北京市海淀区中关村大街1号")
    assert result["province"] == "北京市"
    assert result["code"] == "bj"


def test_parse_address_to_location_city(resolver):
    result = resolver._parse_address_to_location("深圳市南山区科技园")
    assert result["province"] == "广东省"
    assert result["city"] == "深圳市"
    assert result["code"] == "gd"


def test_parse_address_to_location_province(resolver):
    result = resolver._parse_address_to_location("浙江省杭州市西湖区")
    assert result["province"] == "浙江省"
    assert result["code"] == "zj"


def test_parse_address_to_location_unknown(resolver):
    result = resolver._parse_address_to_location("某某地方某某路")
    assert result is None


def test_resolve_from_fallback_data_with_address(resolver):
    fallback = {"registered_address": "深圳市南山区粤海街道科技园"}
    result = resolver.resolve_from_fallback_data(fallback, "腾讯科技有限公司")
    assert result is not None
    assert result["province"] == "广东省"
    assert result["code"] == "gd"


def test_resolve_from_fallback_data_with_company_name(resolver):
    fallback = {"company_name": "深圳市腾讯科技有限公司"}
    result = resolver.resolve_from_fallback_data(fallback, "腾讯科技有限公司")
    assert result is not None
    assert result["province"] == "广东省"


def test_resolve_from_fallback_data_no_location_info(resolver):
    fallback = {"company_name": "腾讯科技有限公司", "registered_capital": "1000万"}
    result = resolver.resolve_from_fallback_data(fallback, "腾讯科技有限公司")
    assert result is None


def test_resolve_from_fallback_data_nested_source(resolver):
    fallback = {
        "aiqicha": {
            "registered_address": "杭州市余杭区文一西路",
        }
    }
    result = resolver.resolve_from_fallback_data(fallback, "阿里巴巴有限公司")
    assert result is not None
    assert result["province"] == "浙江省"


def test_extract_location_from_text_with_address_pattern(resolver):
    html = "<html><body>腾讯科技有限公司 注册地：深圳市南山区</body></html>"
    result = resolver._extract_location_from_text(html, "腾讯科技有限公司")
    assert result is not None
    assert result["province"] == "广东省"


def test_extract_location_from_text_scans_for_city(resolver):
    html = "<html><body>这家公司位于上海市浦东新区，是一家科技企业</body></html>"
    result = resolver._extract_location_from_text(html, "某某公司")
    assert result is not None
    assert result["province"] == "上海市"


@pytest.mark.asyncio
async def test_baidu_search_called_when_name_fails(resolver):
    mock_html = "<html><body>腾讯科技有限公司 注册地：深圳市南山区</body></html>"
    with patch.object(resolver, "_resolve_via_baidu", new_callable=AsyncMock) as mock_baidu:
        mock_baidu.return_value = {"province": "广东省", "city": "深圳市", "code": "gd"}
        result = await resolver.resolve_async("腾讯科技有限公司")

    assert result["code"] == "gd"


@pytest.mark.asyncio
async def test_bing_fallback_when_baidu_fails(resolver):
    with patch.object(resolver, "_resolve_via_baidu", new_callable=AsyncMock, return_value=None), \
         patch.object(resolver, "_resolve_via_bing", new_callable=AsyncMock) as mock_bing:
        mock_bing.return_value = {"province": "浙江省", "city": "杭州市", "code": "zj"}
        result = await resolver.resolve_async("阿里巴巴有限公司")

    assert result["code"] == "zj"
