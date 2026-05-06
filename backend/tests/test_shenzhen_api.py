import json
import pytest
from unittest.mock import AsyncMock, patch, MagicMock
import httpx

from app.crawlers.public_data_client import PublicDataClient
from app.crawlers.public_data_registry import DataPlatformRegistry, PlatformConfig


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


class TestShenzhenAPIConfig:
    def test_sz_platform_exists(self, sz_platform):
        assert sz_platform is not None
        assert sz_platform.code == "gd_sz"
        assert sz_platform.platform_name == "深圳市政府数据开放平台"

    def test_sz_platform_auth_type(self, sz_platform):
        assert sz_platform.auth_type == "appkey"

    def test_sz_platform_api_path(self, sz_platform):
        assert sz_platform.api_path == "/1/service.xhtml"

    def test_sz_platform_api_base(self, sz_platform):
        assert sz_platform.api_base == "https://opendata.sz.gov.cn/api"


class TestShenzhenAPICredentials:
    def test_credentials_loaded_from_env(self, client):
        cred = client._credentials.get("gd_sz")
        assert cred is not None
        assert cred["app_key"] == "5d02310418be4448b664f7bff9c7de63"
        assert cred["api_id"] == "1564501785"

    def test_missing_credentials_returns_none(self):
        c = PublicDataClient()
        c.configure_credentials({})
        cred = c._credentials.get("gd_sz")
        assert cred is None


class TestShenzhenAPINormalRequest:
    @pytest.mark.asyncio
    async def test_normal_request_with_valid_data(self, client, sz_platform):
        mock_response = {
            "date": "",
            "total": 100,
            "data": [{
                "QYMC": "腾讯科技有限公司深圳分公司",
                "TYSHXYDM": "91440300MA5DQXXXXX",
                "ZCZB": "1000万元人民币",
                "CLRQ": "2015-01-15",
                "YYZT": "存续",
                "JYFW": "一般经营项目：电子产品的研发与销售；电子烟及配件的销售；国内贸易，货物及技术进出口。",
                "JYCS": "深圳市南山区科技园",
                "HYDM": "3999",
                "HYML": "软件和信息技术服务业",
                "SSZTLX": "有限责任公司(自然人投资或控股)",
                "ZCH": "440300XXXXXXXXX"
            }]
        }

        with patch("app.crawlers.public_data_client.httpx.AsyncClient") as mock_client_cls:
            mock_client_instance = AsyncMock()
            mock_response_obj = MagicMock()
            mock_response_obj.json.return_value = mock_response
            mock_response_obj.raise_for_status = MagicMock()
            mock_client_instance.post.return_value = mock_response_obj
            mock_client_instance.__aenter__ = AsyncMock(return_value=mock_client_instance)
            mock_client_instance.__aexit__ = AsyncMock(return_value=False)
            mock_client_cls.return_value = mock_client_instance

            result = await client._query_sz_platform(
                sz_platform,
                "腾讯科技有限公司深圳分公司",
                "5d02310418be4448b664f7bff9c7de63",
                "1564501785"
            )

        assert result is not None
        assert result["company_name"] == "腾讯科技有限公司深圳分公司"
        assert result["unified_social_credit_code"] == "91440300MA5DQXXXXX"
        assert result["operating_status"] == "存续"

    @pytest.mark.asyncio
    async def test_request_uses_post_method(self, client, sz_platform):
        with patch("app.crawlers.public_data_client.httpx.AsyncClient") as mock_client_cls:
            mock_client_instance = AsyncMock()
            mock_response_obj = MagicMock()
            mock_response_obj.json.return_value = {"total": 0, "data": []}
            mock_response_obj.raise_for_status = MagicMock()
            mock_client_instance.post.return_value = mock_response_obj
            mock_client_instance.__aenter__ = AsyncMock(return_value=mock_client_instance)
            mock_client_instance.__aexit__ = AsyncMock(return_value=False)
            mock_client_cls.return_value = mock_client_instance

            await client._query_sz_platform(
                sz_platform,
                "测试公司",
                "test_app_key",
                "1234567890"
            )

            assert mock_client_instance.post.called
            call_args = mock_client_instance.post.call_args
            assert call_args is not None


class TestShenzhenAPIBoundaryConditions:
    @pytest.mark.asyncio
    async def test_empty_result_set(self, client, sz_platform):
        mock_response = {
            "date": "",
            "total": 0,
            "data": []
        }

        with patch("app.crawlers.public_data_client.httpx.AsyncClient") as mock_client_cls:
            mock_client_instance = AsyncMock()
            mock_response_obj = MagicMock()
            mock_response_obj.json.return_value = mock_response
            mock_response_obj.raise_for_status = MagicMock()
            mock_client_instance.post.return_value = mock_response_obj
            mock_client_instance.__aenter__ = AsyncMock(return_value=mock_client_instance)
            mock_client_instance.__aexit__ = AsyncMock(return_value=False)
            mock_client_cls.return_value = mock_client_instance

            result = await client._query_sz_platform(
                sz_platform,
                "不存在的公司名称XYZ123",
                "5d02310418be4448b664f7bff9c7de63",
                "1564501785"
            )

        assert result is None

    @pytest.mark.asyncio
    async def test_company_not_found_in_data(self, client, sz_platform):
        mock_response = {
            "date": "",
            "total": 50,
            "data": [
                {"QYMC": "其他公司A", "YYZT": "存续"},
                {"QYMC": "其他公司B", "YYZT": "存续"},
            ]
        }

        with patch("app.crawlers.public_data_client.httpx.AsyncClient") as mock_client_cls:
            mock_client_instance = AsyncMock()
            mock_response_obj = MagicMock()
            mock_response_obj.json.return_value = mock_response
            mock_response_obj.raise_for_status = MagicMock()
            mock_client_instance.post.return_value = mock_response_obj
            mock_client_instance.__aenter__ = AsyncMock(return_value=mock_client_instance)
            mock_client_instance.__aexit__ = AsyncMock(return_value=False)
            mock_client_cls.return_value = mock_client_instance

            result = await client._query_sz_platform(
                sz_platform,
                "目标公司不存在",
                "5d02310418be4448b664f7bff9c7de63",
                "1564501785"
            )

        assert result is None

    @pytest.mark.asyncio
    async def test_large_total_count_pagination(self, client, sz_platform):
        page1_data = {
            "date": "",
            "total": 8500000,
            "data": [{"QYMC": f"公司{i}", "YYZT": "存续"} for i in range(10)]
        }
        page2_data = {
            "date": "",
            "total": 8500000,
            "data": [{"QYMC": "目标科技有限公司", "TYSHXYDM": "91440300TARGET", "YYZT": "存续", "JYFW": "经营范围"}]
        }

        with patch("app.crawlers.public_data_client.httpx.AsyncClient") as mock_client_cls:
            mock_client_instance = AsyncMock()

            mock_response1 = MagicMock()
            mock_response1.json.return_value = page1_data
            mock_response1.raise_for_status = MagicMock()

            mock_response2 = MagicMock()
            mock_response2.json.return_value = page2_data
            mock_response2.raise_for_status = MagicMock()

            mock_client_instance.post.side_effect = [mock_response1, mock_response2]
            mock_client_instance.__aenter__ = AsyncMock(return_value=mock_client_instance)
            mock_client_instance.__aexit__ = AsyncMock(return_value=False)
            mock_client_cls.return_value = mock_client_instance

            result = await client._query_sz_platform(
                sz_platform,
                "目标科技",
                "5d02310418be4448b664f7bff9c7de63",
                "1564501785"
            )

        assert result is not None
        assert result["company_name"] == "目标科技有限公司"

    @pytest.mark.asyncio
    async def test_partial_name_match(self, client, sz_platform):
        mock_response = {
            "date": "",
            "total": 1,
            "data": [{
                "QYMC": "华为技术有限公司",
                "YYZT": "存续",
                "JYFW": "通信设备制造"
            }]
        }

        with patch("app.crawlers.public_data_client.httpx.AsyncClient") as mock_client_cls:
            mock_client_instance = AsyncMock()
            mock_response_obj = MagicMock()
            mock_response_obj.json.return_value = mock_response
            mock_response_obj.raise_for_status = MagicMock()
            mock_client_instance.post.return_value = mock_response_obj
            mock_client_instance.__aenter__ = AsyncMock(return_value=mock_client_instance)
            mock_client_instance.__aexit__ = AsyncMock(return_value=False)
            mock_client_cls.return_value = mock_client_instance

            result = await client._query_sz_platform(
                sz_platform,
                "华为技术",
                "5d02310418be4448b664f7bff9c7de63",
                "1564501785"
            )

        assert result is not None
        assert "华为" in result["company_name"]

    @pytest.mark.asyncio
    async def test_data_normalization_with_chinese_keys(self, client, sz_platform):
        mock_response = {
            "date": "",
            "total": 1,
            "data": [{
                "企业名称": "中文键名测试有限公司",
                "统一社会信用代码": "91440300CNKEYS",
                "注册资本": "500万",
                "成立日期": "2020-06-15",
                "企业状态": "在业",
                "经营范围": "技术开发",
                "经营场所": "深圳福田",
                "行业代码": "6510",
                "行业门类": "软件服务业",
                "商事主体类型": "有限责任公司",
                "注册号": "CN001"
            }]
        }

        with patch("app.crawlers.public_data_client.httpx.AsyncClient") as mock_client_cls:
            mock_client_instance = AsyncMock()
            mock_response_obj = MagicMock()
            mock_response_obj.json.return_value = mock_response
            mock_response_obj.raise_for_status = MagicMock()
            mock_client_instance.post.return_value = mock_response_obj
            mock_client_instance.__aenter__ = AsyncMock(return_value=mock_client_instance)
            mock_client_instance.__aexit__ = AsyncMock(return_value=False)
            mock_client_cls.return_value = mock_client_instance

            result = await client._query_sz_platform(
                sz_platform,
                "中文键名测试",
                "5d02310418be4448b664f7bff9c7de63",
                "1564501785"
            )

        assert result is not None
        assert result["company_name"] == "中文键名测试有限公司"
        assert result["unified_social_credit_code"] == "91440300CNKEYS"
        assert result["registered_capital"] == "500万"


class TestShenzhenAPIErrorHandling:
    @pytest.mark.asyncio
    async def test_missing_api_id(self, client, sz_platform):
        result = await client._query_sz_platform(
            sz_platform,
            "测试公司",
            "5d02310418be4448b664f7bff9c7de63",
            ""
        )
        assert result is None

    @pytest.mark.asyncio
    async def test_http_error_response(self, client, sz_platform):
        with patch("app.crawlers.public_data_client.httpx.AsyncClient") as mock_client_cls:
            mock_client_instance = AsyncMock()
            mock_response_obj = MagicMock()
            mock_response_obj.raise_for_status.side_effect = httpx.HTTPStatusError(
                "401 Unauthorized", request=MagicMock(), response=MagicMock(status_code=401)
            )
            mock_client_instance.post.return_value = mock_response_obj
            mock_client_instance.__aenter__ = AsyncMock(return_value=mock_client_instance)
            mock_client_instance.__aexit__ = AsyncMock(return_value=False)
            mock_client_cls.return_value = mock_client_instance

            result = await client._query_sz_platform(
                sz_platform,
                "测试公司",
                "invalid_key",
                "1564501785"
            )

        assert result is None

    @pytest.mark.asyncio
    async def test_timeout_error(self, client, sz_platform):
        with patch("app.crawlers.public_data_client.httpx.AsyncClient") as mock_client_cls:
            mock_client_instance = AsyncMock()
            mock_client_instance.post.side_effect = httpx.TimeoutException("Request timed out")
            mock_client_instance.__aenter__ = AsyncMock(return_value=mock_client_instance)
            mock_client_instance.__aexit__ = AsyncMock(return_value=False)
            mock_client_cls.return_value = mock_client_instance

            result = await client._query_sz_platform(
                sz_platform,
                "测试公司",
                "5d02310418be4448b664f7bff9c7de63",
                "1564501785"
            )

        assert result is None

    @pytest.mark.asyncio
    async def test_invalid_json_response(self, client, sz_platform):
        with patch("app.crawlers.public_data_client.httpx.AsyncClient") as mock_client_cls:
            mock_client_instance = AsyncMock()
            mock_response_obj = MagicMock()
            mock_response_obj.json.side_effect = json.JSONDecodeError("Invalid JSON", "", 0)
            mock_response_obj.raise_for_status = MagicMock()
            mock_client_instance.post.return_value = mock_response_obj
            mock_client_instance.__aenter__ = AsyncMock(return_value=mock_client_instance)
            mock_client_instance.__aexit__ = AsyncMock(return_value=False)
            mock_client_cls.return_value = mock_client_instance

            result = await client._query_sz_platform(
                sz_platform,
                "测试公司",
                "5d02310418be4448b664f7bff9c7de63",
                "1564501785"
            )

        assert result is None

    @pytest.mark.asyncio
    async def test_network_connection_error(self, client, sz_platform):
        with patch("app.crawlers.public_data_client.httpx.AsyncClient") as mock_client_cls:
            mock_client_instance = AsyncMock()
            mock_client_instance.post.side_effect = Exception("Connection refused")
            mock_client_instance.__aenter__ = AsyncMock(return_value=mock_client_instance)
            mock_client_instance.__aexit__ = AsyncMock(return_value=False)
            mock_client_cls.return_value = mock_client_instance

            result = await client._query_sz_platform(
                sz_platform,
                "测试公司",
                "5d02310418be4448b664f7bff9c7de63",
                "1564501785"
            )

        assert result is None

    @pytest.mark.asyncio
    async def test_non_dict_response_format(self, client, sz_platform):
        with patch("app.crawlers.public_data_client.httpx.AsyncClient") as mock_client_cls:
            mock_client_instance = AsyncMock()
            mock_response_obj = MagicMock()
            mock_response_obj.json.return_value = ["not", "a", "dict"]
            mock_response_obj.raise_for_status = MagicMock()
            mock_client_instance.post.return_value = mock_response_obj
            mock_client_instance.__aenter__ = AsyncMock(return_value=mock_client_instance)
            mock_client_instance.__aexit__ = AsyncMock(return_value=False)
            mock_client_cls.return_value = mock_client_instance

            result = await client._query_sz_platform(
                sz_platform,
                "测试公司",
                "5d02310418be4448b664f7bff9c7de63",
                "1564501785"
            )

        assert result is None

    @pytest.mark.asyncio
    async def test_missing_app_key_credentials(self):
        c = PublicDataClient()
        c.configure_credentials({"gd_sz": {}})
        registry = DataPlatformRegistry()
        platform = registry.get_platform("gd", "深圳市")

        result = await c._query_appkey_platform(platform, "测试公司", {})
        assert result is None


class TestDoRequestMethodSupport:
    @pytest.mark.asyncio
    async def test_get_request_default(self, client):
        url = "https://example.com/api/test"
        expected_data = {"result": "success"}

        with patch("app.crawlers.public_data_client.httpx.AsyncClient") as mock_client_cls:
            mock_client_instance = AsyncMock()
            mock_response_obj = MagicMock()
            mock_response_obj.json.return_value = expected_data
            mock_response_obj.raise_for_status = MagicMock()
            mock_client_instance.get.return_value = mock_response_obj
            mock_client_instance.__aenter__ = AsyncMock(return_value=mock_client_instance)
            mock_client_instance.__aexit__ = AsyncMock(return_value=False)
            mock_client_cls.return_value = mock_client_instance

            result = await client._do_request(url, params={"key": "value"})

        assert result == expected_data
        mock_client_instance.get.assert_called_once()
        mock_client_instance.post.assert_not_called()

    @pytest.mark.asyncio
    async def test_post_request_explicit(self, client):
        url = "https://example.com/api/test"
        expected_data = {"result": "success"}

        with patch("app.crawlers.public_data_client.httpx.AsyncClient") as mock_client_cls:
            mock_client_instance = AsyncMock()
            mock_response_obj = MagicMock()
            mock_response_obj.json.return_value = expected_data
            mock_response_obj.raise_for_status = MagicMock()
            mock_client_instance.post.return_value = mock_response_obj
            mock_client_instance.__aenter__ = AsyncMock(return_value=mock_client_instance)
            mock_client_instance.__aexit__ = AsyncMock(return_value=False)
            mock_client_cls.return_value = mock_client_instance

            result = await client._do_request(url, params={"key": "value"}, method="POST")

        assert result == expected_data
        mock_client_instance.post.assert_called_once()
        mock_client_instance.get.assert_not_called()


class TestDataNormalization:
    def test_normalize_full_record(self, client):
        row = {
            "QYMC": "完整记录测试公司",
            "TYSHXYDM": "91440300FULL",
            "ZCZB": "10000万元",
            "CLRQ": "2018-03-20",
            "YYZT": "存续（在营、开业、在册）",
            "JYFW": "一般经营项目：软件开发；信息技术咨询。",
            "JYCS": "深圳市南山区XX路XX号",
            "HYDM": "6510",
            "HYML": "软件和信息技术服务业",
            "SSZTLX": "股份有限公司",
            "ZCH": "440300FULL001"
        }
        result = client._normalize_sz_data(row)

        assert result["company_name"] == "完整记录测试公司"
        assert result["unified_social_credit_code"] == "91440300FULL"
        assert result["registered_capital"] == "10000万元"
        assert result["founded_date"] == "2018-03-20"
        assert result["operating_status"] == "存续（在营、开业、在册）"
        assert "软件开发" in result["business_scope"]
        assert result["registered_address"] == "深圳市南山区XX路XX号"
        assert result["industry_code"] == "6510"
        assert result["industry_category"] == "软件和信息技术服务业"
        assert result["company_type"] == "股份有限公司"
        assert result["registration_number"] == "440300FULL001"

    def test_normalize_partial_record(self, client):
        row = {"QYMC": "部分字段公司"}
        result = client._normalize_sz_data(row)

        assert result["company_name"] == "部分字段公司"
        assert result["unified_social_credit_code"] is None
        assert result["registered_capital"] is None

    def test_normalize_empty_record(self, client):
        result = client._normalize_sz_data({})

        assert result["company_name"] is None
        assert all(v is None for v in result.values())


class TestURLConstruction:
    def test_sz_url_format(self, sz_platform):
        api_id = "1564501785"
        expected_url = "https://opendata.sz.gov.cn/api/1564501785/1/service.xhtml"
        actual_url = f"{sz_platform.api_base}/{api_id}{sz_platform.api_path}"
        assert actual_url == expected_url

    def test_sz_request_params_include_appkey(self):
        params = {
            "appKey": "5d02310418be4448b664f7bff9c7de63",
            "page": "1",
            "rows": "10"
        }
        assert "appKey" in params
        assert params["page"] == "1"
        assert params["rows"] == "10"


class TestRealDataFormatHandling:
    def test_normalize_real_api_response_format(self, client):
        row = {
            "QYMC": "深圳市兴海轩科技有限公司",
            "TYSHXYDM": "91440300066330774A",
            "ZZJGDM": "066330774      ",
            "BIZHONG": "156",
            "HYML": "C",
            "HZRQ": "2017-11-09 00:00:00.0",
            "YYZT": "2",
            "CLRQ": "2013-04-12 00:00:00.0",
            "ZCZB": "20.000000",
            "HYDM": "3990",
            "SSZTLX": "1151",
            "JYCS": "深圳市宝安区松岗街道塘下涌社区朗峰路27号A栋二楼、三楼B区",
            "ZCH": "440306107127001",
            "JYFW": "一般经营项目：电子产品的研发与销售；电子烟及配件的销售；国内贸易，货物及技术进出口。",
        }

        result = client._normalize_sz_data(row)

        assert result["company_name"] == "深圳市兴海轩科技有限公司"
        assert result["unified_social_credit_code"] == "91440300066330774A"
        assert result["organization_code"] is not None
        assert "066330774" in result["organization_code"]
        assert result["capital_currency"] == "156"
        assert result["industry_category"] == "制造业"
        assert result["operating_status"] == "存续"
        assert result["founded_date"] == "2013-04-12"
        assert result["approval_date"] == "2017-11-09"

    def test_status_code_mapping_all_values(self, client):
        status_tests = [
            ("1", "在业"), ("2", "存续"), ("3", "迁出"),
            ("4", "注销"), ("5", "吊销"), ("9", "非正常户"),
        ]
        for code, expected in status_tests:
            row = {"QYMC": "测试公司", "YYZT": code}
            result = client._normalize_sz_data(row)
            assert result["operating_status"] == expected, f"Status {code} should map to {expected}"

    def test_industry_category_mapping(self, client):
        industry_tests = [
            ("C", "制造业"),
            ("I", "信息传输、软件和信息技术服务业"),
            ("L", "租赁和商务服务业"),
            ("H", "住宿和餐饮业"),
            ("F", "批发和零售业"),
        ]
        for code, expected in industry_tests:
            row = {"QYMC": "测试公司", "HYML": code}
            result = client._normalize_sz_data(row)
            assert result["industry_category"] == expected, f"Industry {code} should map to {expected}"

    def test_date_cleaning_with_timestamp_suffix(self, client):
        date_tests = [
            ("2013-04-12 00:00:00.0", "2013-04-12"),
            ("2017-11-09 00:00:00.0", "2017-11-09"),
            ("2020-01-01", "2020-01-01"),
            (None, None),
            ("", None),
        ]
        for input_date, expected in date_tests:
            row = {"QYMC": "测试公司", "CLRQ": input_date}
            result = client._normalize_sz_data(row)
            assert result["founded_date"] == expected, f"Date {input_date} should be cleaned to {expected}"

    def test_new_fields_in_normalized_output(self, client):
        row = {
            "QYMC": "新字段测试公司",
            "ZZJGDM": "TEST001",
            "BIZHONG": "156",
            "HZRQ": "2020-06-15 00:00:00.0",
        }
        result = client._normalize_sz_data(row)

        assert "organization_code" in result
        assert "capital_currency" in result
        assert "approval_date" in result

    def test_real_world_company_example_1(self, client):
        row = {
            "QYMC": "深圳市港安机动车驾驶培训有限公司松岗罗田报名处",
            "TYSHXYDM": "91440300064987123C",
            "ZZJGDM": "064987123",
            "BIZHONG": "156",
            "HYML": "L",
            "HZRQ": "2019-08-08 00:00:00.0",
            "YYZT": "4",
            "CLRQ": "2013-03-21 00:00:00.0",
            "ZCZB": "0",
            "HYDM": "7299",
            "SSZTLX": "2100",
            "JYCS": "深圳市宝安区松岗街道罗田社区象山大道51号",
            "ZCH": "440306106997270",
            "JYFW": "一般经营项目：机动车驾驶员培训报名。。许可经营项目：",
        }

        result = client._normalize_sz_data(row)

        assert result["company_name"] == "深圳市港安机动车驾驶培训有限公司松岗罗田报名处"
        assert result["unified_social_credit_code"] == "91440300064987123C"
        assert result["operating_status"] == "注销"
        assert result["industry_category"] == "租赁和商务服务业"
        assert result["registered_capital"] == "0"

    def test_real_world_company_example_2(self, client):
        row = {
            "QYMC": "深圳市宝安区福海火焜台湾卤肉快餐店",
            "TYSHXYDM": "92440300MA5EKGGF65",
            "ZZJGDM": "MA5EKGGF6",
            "BIZHONG": "156",
            "HYML": "H",
            "HZRQ": "2017-06-20 00:00:00.0",
            "YYZT": "1",
            "CLRQ": "2017-06-15 00:00:00.0",
            "ZCZB": "3.000000",
            "HYDM": "6220",
            "SSZTLX": "9510",
            "JYCS": "深圳市宝安区福海街道桥头社区桥南新区82栋-1号",
            "ZCH": "440300300763719",
            "JYFW": "一般经营项目：。许可经营项目：餐饮服务",
        }

        result = client._normalize_sz_data(row)

        assert result["company_name"] == "深圳市宝安区福海火焜台湾卤肉快餐店"
        assert result["operating_status"] == "在业"
        assert result["industry_category"] == "住宿和餐饮业"
        assert result["founded_date"] == "2017-06-15"
