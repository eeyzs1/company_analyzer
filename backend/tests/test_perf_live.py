import asyncio
import sys
import os
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.crawlers.public_data_client import PublicDataClient
from app.crawlers.public_data_registry import DataPlatformRegistry


async def test_performance():
    print("=" * 60)
    print("🚀 性能优化验证 - 真实API搜索测试")
    print("=" * 60)

    client = PublicDataClient()
    client.configure_credentials({
        "gd_sz": {
            "app_key": "5d02310418be4448b664f7bff9c7de63",
            "api_id": "1564501785"
        }
    })

    registry = DataPlatformRegistry()
    platform = registry.get_platform("gd", "深圳市")

    companies = [
        ("腾讯科技", "知名科技公司"),
        ("华为技术", "通信巨头"),
        ("比亚迪", "新能源汽车"),
        ("招商银行", "金融机构"),
        ("大疆创新", "无人机公司"),
        ("顺丰速运", "物流公司"),
    ]

    results = []
    for name, desc in companies:
        start = time.time()
        try:
            result = await client._query_sz_platform(
                platform,
                name,
                "5d02310418be4448b664f7bff9c7de63",
                "1564501785"
            )
            elapsed = time.time() - start

            if result:
                status = f"✅ 找到: {result['company_name']}"
                fields = len([k for k, v in result.items() if v is not None])
                results.append({"name": name, "found": True, "time": elapsed, "fields": fields})
                print(f"\n{status}")
                print(f"   描述: {desc}")
                print(f"   耗时: {elapsed:.2f}s")
                print(f"   字段数: {fields}/14")
                print(f"   状态: {result.get('operating_status', '-')}")
                print(f"   行业: {result.get('industry_category', '-')}")
            else:
                status = "⚠️ 未找到"
                results.append({"name": name, "found": False, "time": elapsed})
                print(f"\n{status} | {name} ({desc}) - {elapsed:.2f}s")
        except Exception as e:
            elapsed = time.time() - start
            results.append({"name": name, "found": False, "time": elapsed, "error": str(e)})
            print(f"\n❌ 错误: {name} - {e} ({elapsed:.2f}s)")

    print("\n" + "=" * 60)
    print("📊 性能测试总结")
    print("=" * 60)

    found_count = sum(1 for r in results if r.get("found"))
    total_time = sum(r["time"] for r in results)
    avg_time = total_time / len(results) if results else 0

    print(f"\n   搜索成功率: {found_count}/{len(results)}")
    print(f"   总耗时: {total_time:.2f}s")
    print(f"   平均耗时: {avg_time:.2f}s")

    if found_count > 0:
        found_results = [r for r in results if r.get("found")]
        max_fields = max(r.get("fields", 0) for r in found_results)
        print(f"   最大字段数: {max_fields}/14")


if __name__ == "__main__":
    asyncio.run(test_performance())
