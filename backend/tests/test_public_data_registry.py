import pytest

from app.crawlers.public_data_registry import DataPlatformRegistry


@pytest.fixture
def registry():
    return DataPlatformRegistry()


def test_get_platform_by_province_code(registry):
    platform = registry.get_platform("gd")
    assert platform is not None
    assert platform.province == "广东省"
    assert platform.auth_type == "hmac"


def test_get_platform_by_city_first(registry):
    platform = registry.get_platform("gd", "深圳市")
    assert platform is not None
    assert platform.platform_name == "深圳市政府数据开放平台"
    assert platform.auth_type == "appkey"


def test_get_platform_fallback_to_province(registry):
    platform = registry.get_platform("gd", "东莞市")
    assert platform is not None
    assert platform.province == "广东省"


def test_get_platform_unknown_code(registry):
    platform = registry.get_platform("xx")
    assert platform is None


def test_get_platforms_for_location_city_first(registry):
    platforms = registry.get_platforms_for_location("gd", "深圳市")
    assert len(platforms) >= 1
    assert platforms[0].platform_name == "深圳市政府数据开放平台"


def test_get_platforms_for_location_province_only(registry):
    platforms = registry.get_platforms_for_location("zj")
    assert len(platforms) >= 1
    assert platforms[0].province == "浙江省"


def test_get_all_platforms(registry):
    all_platforms = registry.get_all_platforms()
    assert len(all_platforms) > 20
    assert "gd" in all_platforms
    assert "深圳市" in all_platforms


def test_shandong_sub_platforms(registry):
    yt = registry.get_platform("sd", "烟台市")
    assert yt is not None
    assert "烟台" in yt.platform_name

    wf = registry.get_platform("sd", "潍坊市")
    assert wf is not None
    assert "潍坊" in wf.platform_name


def test_zhejiang_sub_platforms(registry):
    jh = registry.get_platform("zj", "金华市")
    assert jh is not None
    assert "金华" in jh.platform_name
