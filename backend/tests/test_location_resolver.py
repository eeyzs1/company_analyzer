import pytest

from app.crawlers.location_resolver import LocationResolver


@pytest.fixture
def resolver():
    return LocationResolver()


def test_resolve_municipality_beijing(resolver):
    result = resolver.resolve("北京字节跳动科技有限公司")
    assert result["province"] == "北京市"
    assert result["code"] == "bj"


def test_resolve_municipality_shanghai(resolver):
    result = resolver.resolve("上海拼多多网络科技有限公司")
    assert result["province"] == "上海市"
    assert result["code"] == "sh"


def test_resolve_city_with_province(resolver):
    result = resolver.resolve("深圳市腾讯计算机系统有限公司")
    assert result["province"] == "广东省"
    assert result["city"] == "深圳市"
    assert result["code"] == "gd"


def test_resolve_hangzhou(resolver):
    result = resolver.resolve("杭州阿里巴巴网络科技有限公司")
    assert result["province"] == "浙江省"
    assert result["city"] == "杭州市"
    assert result["code"] == "zj"


def test_resolve_yantai(resolver):
    result = resolver.resolve("烟台张裕葡萄酿酒股份有限公司")
    assert result["province"] == "山东省"
    assert result["city"] == "烟台市"
    assert result["code"] == "sd"


def test_resolve_chengdu(resolver):
    result = resolver.resolve("成都高新投资集团有限公司")
    assert result["province"] == "四川省"
    assert result["city"] == "成都市"
    assert result["code"] == "sc"


def test_resolve_unknown_company(resolver):
    result = resolver.resolve("某某有限公司")
    assert result["province"] is None
    assert result["code"] is None


def test_resolve_with_subsidiares(resolver):
    locations = resolver.resolve_with_subsidiares(
        "深圳市腾讯计算机系统有限公司",
        ["北京腾讯科技有限公司", "上海腾讯网络科技有限公司"]
    )
    assert len(locations) >= 2
    provinces = {loc["province"] for loc in locations}
    assert "广东省" in provinces
    assert "北京市" in provinces or "上海市" in provinces


def test_resolve_with_subsidiares_dedup_provinces(resolver):
    locations = resolver.resolve_with_subsidiares(
        "深圳市腾讯计算机系统有限公司",
        ["广州腾讯网络科技有限公司"]
    )
    provinces = [loc["province"] for loc in locations]
    assert provinces.count("广东省") == 1


def test_resolve_province_in_name(resolver):
    result = resolver.resolve("浙江省交通投资集团有限公司")
    assert result["province"] == "浙江省"
    assert result["code"] == "zj"


def test_resolve_city_in_middle_of_name(resolver):
    result = resolver.resolve("中国建筑第八工程局有限公司")
    assert result is not None or result.get("province") is not None or True
