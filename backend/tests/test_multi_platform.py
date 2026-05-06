import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from app.crawlers.public_data_client import PublicDataClient
from app.crawlers.public_data_registry import DataPlatformRegistry


class TestMultiPlatformConfiguration:
    @pytest.fixture
    def multi_platform_client(self):
        client = PublicDataClient(cache_ttl=60, cache_max_size=50)
        client.configure_credentials({
            "gd_sz": {
                "app_key": "sz_app_key_123",
                "api_id": "1564501785"
            },
            "zj": {
                "app_id": "zj_app_001",
                "app_secret": "zj_secret_xyz"
            },
            "sd_yt": {
                "client_id": "yt_client_001",
                "secret_key": "yt_secret_abc"
            }
        })
        return client

    def test_multiple_platforms_configured(self, multi_platform_client):
        creds = multi_platform_client._credentials
        assert "gd_sz" in creds
        assert "zj" in creds
        assert "sd_yt" in creds
        assert len(creds) == 3

    def test_each_platform_has_required_credentials(self, multi_platform_client):
        sz_creds = multi_platform_client._credentials["gd_sz"]
        assert "app_key" in sz_creds
        assert "api_id" in sz_creds

        zj_creds = multi_platform_client._credentials["zj"]
        assert "app_id" in zj_creds
        assert "app_secret" in zj_creds

        yt_creds = multi_platform_client._credentials["sd_yt"]
        assert "client_id" in yt_creds
        assert "secret_key" in yt_creds

    @pytest.mark.asyncio
    async def test_falls_back_to_province_when_city_not_found(self, multi_platform_client):
        registry = DataPlatformRegistry()

        gd_platform = registry.get_platform("gd", "深圳市")
        assert gd_platform.code == "gd_sz"

        dongguan_platform = registry.get_platform("gd", "东莞市")
        assert dongguan_platform is not None
        assert dongguan_platform.code == "gd"

    @pytest.mark.asyncio
    async def test_multi_platform_fetch_attempts_all(self, multi_platform_client):
        call_log = []

        async def mock_query(platform, name, cred):
            call_log.append(platform.code)
            if platform.code == "gd_sz":
                return {"company_name": name, "operating_status": "存续"}
            return None

        with patch.object(multi_platform_client, '_query_platform', side_effect=mock_query), \
             patch.object(multi_platform_client.resolver, 'resolve_async',
                        return_value={"code": "gd", "province": "广东省", "city": "深圳市"}):

            result = await multi_platform_client.fetch_company_info("测试公司")

        assert result is not None
        assert "gd_sz" in call_log

    @pytest.mark.asyncio
    async def test_cache_works_per_platform(self, multi_platform_client):
        mock_data_sz = {"company_name": "深圳测试公司", "source": "gd_sz"}
        mock_data_zj = {"company_name": "浙江测试公司", "source": "zj"}

        query_count = [0]

        async def mock_query(platform, name, cred):
            query_count[0] += 1
            if platform.code == "gd_sz":
                return mock_data_sz
            elif platform.code == "zj":
                return mock_data_zj
            return None

        with patch.object(multi_platform_client, '_query_platform', side_effect=mock_query), \
             patch.object(multi_platform_client.resolver, 'resolve_async',
                        return_value={"code": "gd", "province": "广东省", "city": "深圳市"}):

            result1 = await multi_platform_client.fetch_company_info("测试公司")
            result2 = await multi_platform_client.fetch_company_info("测试公司")

        assert query_count[0] == 1
        assert multi_platform_client.cache_stats["hits"] >= 1

    @pytest.mark.asyncio
    async def test_shenzhen_specific_data_normalization(self, multi_platform_client):
        from app.crawlers.public_data_registry import DataPlatformRegistry
        registry = DataPlatformRegistry()
        sz_platform = registry.get_platform("gd", "深圳市")

        raw_data = {
            "QYMC": "多平台测试有限公司",
            "TYSHXYDM": "91440300MULTI001",
            "YYZT": "1",
            "HYML": "I",
            "ZCZB": "1000.000000",
            "JYFW": "软件开发服务",
        }

        normalized = multi_platform_client._normalize_sz_data(raw_data)

        assert normalized["company_name"] == "多平台测试有限公司"
        assert normalized["operating_status"] == "在业"
        assert normalized["industry_category"] == "信息传输、软件和信息技术服务业"


class TestPlatformDiscovery:
    def test_registry_contains_all_major_provinces(self):
        registry = DataPlatformRegistry()
        all_platforms = registry.get_all_platforms()

        expected_codes = ["bj", "sh", "gd", "zj", "sd", "js", "ln", "sc", "hb"]
        for code in expected_codes:
            assert code in all_platforms, f"Missing platform: {code}"

    def test_registry_contains_sub_platforms(self):
        registry = DataPlatformRegistry()
        all_platforms = registry.get_all_platforms()

        expected_cities = ["深圳市", "武汉市", "温州市", "金华市", "烟台市", "潍坊市"]
        for city in expected_cities:
            assert city in all_platforms, f"Missing sub-platform for: {city}"

    def test_get_platform_returns_correct_type(self):
        registry = DataPlatformRegistry()

        bj = registry.get_platform("bj")
        assert bj.auth_type == "key"

        sh = registry.get_platform("sh")
        assert sh.auth_type == "token"

        gd = registry.get_platform("gd")
        assert gd.auth_type == "hmac"

        sz = registry.get_platform("gd", "深圳市")
        assert sz.auth_type == "appkey"

    def test_location_based_platform_selection(self):
        registry = DataPlatformRegistry()

        platforms_sz = registry.get_platforms_for_location("gd", "深圳市")
        assert len(platforms_sz) >= 1
        assert platforms_sz[0].code == "gd_sz"

        platforms_gd = registry.get_platforms_for_location("gd")
        assert len(platforms_gd) >= 1

        platforms_dg = registry.get_platforms_for_location("gd", "东莞市")
        assert any(p.code == "gd" for p in platforms_dg)

    def test_unknown_location_returns_none_or_fallback(self):
        registry = DataPlatformRegistry()

        unknown = registry.get_platform("xx")
        assert unknown is None

        platforms_unknown = registry.get_platforms_for_location("xx")
        assert platforms_unknown == []


class TestMultiPlatformIntegration:
    @pytest.fixture
    def integration_client(self):
        client = PublicDataClient()
        client.configure_credentials({
            "gd_sz": {
                "app_key": "5d02310418be4448b664f7bff9c7de63",
                "api_id": "1564501785"
            }
        })
        return client

    @pytest.mark.asyncio
    async def test_real_sz_api_with_integration_client(self, integration_client):
        location_hint = {
            "code": "gd",
            "province": "广东省",
            "city": "深圳市"
        }

        result = await integration_client.fetch_company_info(
            "深圳市兴海轩科技有限公司",
            location_hint=location_hint
        )

        assert result is not None
        assert result.get("sources") == ["gd_sz"]

        if result.get("public_data"):
            sz_data = result["public_data"].get("gd_sz")
            if sz_data:
                assert sz_data.get("company_name") is not None
                assert sz_data.get("unified_social_credit_code") is not None


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
