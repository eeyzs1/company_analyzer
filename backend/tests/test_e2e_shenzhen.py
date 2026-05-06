import asyncio
import json
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.crawlers.public_data_client import PublicDataClient


TEST_COMPANIES = [
    {"name": "腾讯科技（深圳）有限公司", "expected_in_shenzhen": True},
    {"name": "华为技术有限公司", "expected_in_shenzhen": True},
    {"name": "深圳市兴海轩科技有限公司", "expected_in_shenzhen": True},
    {"name": "比亚迪股份有限公司", "expected_in_shenzhen": True},
    {"name": "招商银行股份有限公司", "expected_in_shenzhen": True},
]


async def test_e2e_basic_flow():
    print("=" * 70)
    print("🔄 步骤 1: 端到端流程测试 - 完整调用链路验证")
    print("=" * 70)
    print("\n📋 测试场景: 输入公司名 → 调用深圳API → 返回结构化数据\n")

    client = PublicDataClient()
    client.configure_credentials({
        "gd_sz": {
            "app_key": "5d02310418be4448b664f7bff9c7de63",
            "api_id": "1564501785"
        }
    })

    results = []

    for i, test_case in enumerate(TEST_COMPANIES, 1):
        company_name = test_case["name"]
        print(f"\n{'─' * 60}")
        print(f"📌 测试 {i}/{len(TEST_COMPANIES)}: {company_name}")
        print(f"{'─' * 60}")

        try:
            location_hint = {
                "code": "gd",
                "province": "广东省",
                "city": "深圳市"
            }

            result = await client.fetch_company_info(company_name, location_hint=location_hint)

            if result:
                print(f"✅ 获取成功!")
                print(f"   📊 数据来源: {result.get('sources', [])}")

                if result.get('public_data'):
                    for source, data in result['public_data'].items():
                        if data and isinstance(data, dict):
                            print(f"\n   📋 结构化数据字段:")
                            for key, value in data.items():
                                if value is not None:
                                    val_display = str(value)[:60] + "..." if len(str(value)) > 60 else str(value)
                                    print(f"      • {key}: {val_display}")
                            results.append({
                                "company": company_name,
                                "found": True,
                                "fields_count": len([k for k, v in data.items() if v is not None]),
                                "data": data
                            })
                        else:
                            print(f"   ⚠️ 数据为空")
                            results.append({"company": company_name, "found": False})
                else:
                    print(f"   ⚠️ 未找到匹配的公共数据")
                    results.append({"company": company_name, "found": False})
            else:
                print(f"❌ 返回结果为空")
                results.append({"company": company_name, "found": False})

        except Exception as e:
            print(f"❌ 异常: {type(e).__name__}: {e}")
            results.append({"company": company_name, "error": str(e)})

    return results


async def test_direct_sz_api_call():
    print("\n\n" + "=" * 70)
    print("🔗 直接 API 调用测试 (绕过位置解析)")
    print("=" * 70)

    client = PublicDataClient()
    client.configure_credentials({
        "gd_sz": {
            "app_key": "5d02310418be4448b664f7bff9c7de63",
            "api_id": "1564501785"
        }
    })

    from app.crawlers.public_data_registry import DataPlatformRegistry
    registry = DataPlatformRegistry()
    sz_platform = registry.get_platform("gd", "深圳市")

    company_name = "腾讯科技"
    print(f"\n🎯 搜索目标: '{company_name}'")

    try:
        result = await client._query_sz_platform(
            sz_platform,
            company_name,
            "5d02310418be4448b664f7bff9c7de63",
            "1564501785"
        )

        if result:
            print("\n✅ 找到公司信息:")
            for key, value in result.items():
                if value is not None:
                    val_str = str(value)[:80] + "..." if len(str(value)) > 80 else str(value)
                    print(f"   {key}: {val_str}")
            return True, result
        else:
            print("⚠️ 未找到匹配的公司")
            return False, None
    except Exception as e:
        print(f"❌ 错误: {e}")
        return False, None


async def test_data_quality_validation():
    print("\n\n" + "=" * 70)
    print("✅ 数据质量验证 - 检查关键字段完整性")
    print("=" * 70)

    required_fields = [
        "company_name",
        "unified_social_credit_code",
        "registered_capital",
        "operating_status",
        "industry_category",
        "business_scope",
    ]

    optional_fields = [
        "organization_code",
        "capital_currency",
        "founded_date",
        "approval_date",
        "registered_address",
        "industry_code",
        "company_type",
        "registration_number",
    ]

    client = PublicDataClient()
    client.configure_credentials({
        "gd_sz": {
            "app_key": "5d02310418be4448b664f7bff9c7de63",
            "api_id": "1564501785"
        }
    })

    from app.crawlers.public_data_registry import DataPlatformRegistry
    registry = DataPlatformRegistry()
    sz_platform = registry.get_platform("gd", "深圳市")

    sample_row = {
        "QYMC": "深圳测试数据质量验证有限公司",
        "TYSHXYDM": "91440300QUALITY001",
        "ZZJGDM": "QUALITY001",
        "BIZHONG": "156",
        "HYML": "I",
        "HZRQ": "2020-01-15 00:00:00.0",
        "YYZT": "2",
        "CLRQ": "2019-06-20 00:00:00.0",
        "ZCZB": "500.000000",
        "HYDM": "6510",
        "SSZTLX": "1151",
        "JYCS": "深圳市南山区高新技术产业园",
        "ZCH": "440300QUALITY001",
        "JYFW": "一般经营项目：软件开发；信息技术咨询；数据处理服务。",
    }

    normalized = client._normalize_sz_data(sample_row)

    print(f"\n📋 必填字段检查 ({len(required_fields)} 个):")
    required_pass = 0
    for field in required_fields:
        value = normalized.get(field)
        status = "✅" if value else "❌"
        if value:
            required_pass += 1
        print(f"   {status} {field}: {'有值' if value else '缺失'}")

    print(f"\n📋 可选字段检查 ({len(optional_fields)} 个):")
    optional_pass = 0
    for field in optional_fields:
        value = normalized.get(field)
        status = "✅" if value else "⚪"
        if value:
            optional_pass += 1
        print(f"   {status} {field}: {'有值' if value else '空'}")

    total_required = len(required_fields)
    total_optional = len(optional_fields)

    print(f"\n📊 数据完整性评分:")
    print(f"   必填字段: {required_pass}/{total_required} ({required_pass/total_required*100:.0f}%)")
    print(f"   可选字段: {optional_pass}/{total_optional} ({optional_pass/total_optional*100:.0f}%)")

    all_pass = required_pass == total_required
    print(f"\n{'🎉 数据质量验证通过!' if all_pass else '⚠️ 存在必填字段缺失'}")

    return all_pass, normalized


async def test_full_pipeline_with_mock_location():
    print("\n\n" + "=" * 70)
    print("🏭 完整业务流程模拟 (含位置解析)")
    print("=" * 70)

    from app.crawlers.business_crawler import BusinessCrawler

    crawler = BusinessCrawler()

    test_companies = ["深圳市兴海轩科技有限公司"]

    for company_name in test_companies:
        print(f"\n🎯 分析目标: {company_name}")
        print(f"{'─' * 50}")

        try:
            result = await crawler.crawl(company_name)

            if result:
                print(f"\n✅ 爬取完成!")
                print(f"   📊 数据源类型: {result.get('data_source_type', 'unknown')}")
                print(f"   🔗 数据来源: {result.get('sources', [])}")

                key_fields = [
                    ("企业名称", "company_name"),
                    ("统一社会信用代码", "unified_social_credit_code"),
                    ("注册资本", "registered_capital"),
                    ("成立日期", "founded_date"),
                    ("经营状态", "operating_status"),
                    ("经营范围", "business_scope"),
                    ("行业", "industry"),
                    ("注册地址", "registered_address"),
                    ("企业类型", "company_type"),
                ]

                print(f"\n   📋 关键信息:")
                for label, field in key_fields:
                    value = result.get(field)
                    if value:
                        display_val = str(value)[:50] + "..." if len(str(value)) > 50 else str(value)
                        print(f"      {label}: {display_val}")
                    else:
                        print(f"      {label}: -")

                has_core_data = bool(
                    result.get("registered_capital") or
                    result.get("business_scope")
                )

                print(f"\n   核心数据可用: {'是' if has_core_data else '否'}")
                return True, result
            else:
                print("❌ 未获取到任何数据")
                return False, None

        except Exception as e:
            print(f"❌ 流程异常: {type(e).__name__}: {e}")
            import traceback
            traceback.print_exc()
            return False, None


async def main():
    print("╔════════════════════════════════════════════════════════════╗")
    print("║     深圳商事主体接口 - 端到端集成测试                       ║")
    print("║     验证完整调用链路: 输入→解析→查询→标准化→输出           ║")
    print("╚════════════════════════════════════════════════════════════╝\n")

    summary = {}

    print("\n▶ 开始执行端到端测试...\n")
    results = await test_e2e_basic_flow()
    summary["e2e_basic"] = {
        "passed": sum(1 for r in results if r.get("found")),
        "total": len(results),
        "details": results
    }

    success, api_result = await test_direct_sz_api_call()
    summary["direct_api"] = {"success": success}

    quality_pass, normalized_data = await test_data_quality_validation()
    summary["data_quality"] = {"pass": quality_pass}

    pipeline_success, pipeline_result = await test_full_pipeline_with_mock_location()
    summary["full_pipeline"] = {"success": pipeline_success}

    print("\n\n" + "=" * 70)
    print("📊 端到端测试总结报告")
    print("=" * 70)

    e2e = summary["e2e_basic"]
    print(f"\n1️⃣ 基础端到端测试:")
    print(f"   成功率: {e2e['passed']}/{e2e['total']} ({e2e['passed']/max(e2e['total'],1)*100:.0f}%)")
    for detail in e2e["details"]:
        icon = "✅" if detail.get("found") else "❌"
        fields = detail.get("fields_count", 0)
        extra = f" ({fields}个字段)" if detail.get("found") else ""
        print(f"   {icon} {detail['company']}{extra}")

    print(f"\n2️⃣ 直接API调用: {'✅ 通过' if summary['direct_api']['success'] else '❌ 失败'}")
    print(f"\n3️⃣ 数据质量验证: {'✅ 通过' if summary['data_quality']['pass'] else '❌ 失败'}")
    print(f"\n4️⃣ 完整业务流程: {'✅ 通过' if summary['full_pipeline']['success'] else '❌ 失败'}")

    all_passed = (
        e2e["passed"] > 0 and
        summary["direct_api"]["success"] and
        summary["data_quality"]["pass"]
    )

    print("\n" + "=" * 70)
    if all_passed:
        print("🎉 端到端流程验证完成！系统已准备好处理真实请求。")
    else:
        print("⚠️ 部分测试未通过，请检查日志。")
    print("=" * 70)


if __name__ == "__main__":
    asyncio.run(main())
