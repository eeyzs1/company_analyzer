import asyncio
import json
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import httpx
from app.config import settings


API_URL = "https://opendata.sz.gov.cn/api/1564501785/1/service.xhtml"
APP_KEY = "5d02310418be4448b664f7bff9c7de63"


async def test_basic_connection():
    print("=" * 60)
    print("🔗 测试 1: 基础连接测试 - 获取数据总量")
    print("=" * 60)

    params = {
        "appKey": APP_KEY,
        "page": "1",
        "rows": "1"
    }

    try:
        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.post(API_URL, data=params)
            response.raise_for_status()
            data = response.json()

        print(f"✅ HTTP 状态码: {response.status_code}")
        print(f"📊 返回数据类型: {type(data)}")
        print(f"📋 返回内容预览:\n{json.dumps(data, ensure_ascii=False, indent=2)}")

        if isinstance(data, dict):
            total = data.get("total", "N/A")
            date_val = data.get("date", "N/A")
            rows_data = data.get("data", [])
            print(f"\n📈 数据总量 (total): {total}")
            print(f"📅 更新日期 (date): {date_val}")
            print(f"📄 当前页记录数: {len(rows_data)}")

        return True, data
    except httpx.HTTPStatusError as e:
        print(f"❌ HTTP 错误: {e.response.status_code}")
        print(f"   响应内容: {e.response.text[:500]}")
        return False, None
    except Exception as e:
        print(f"❌ 请求失败: {type(e).__name__}: {e}")
        return False, None


async def test_fetch_sample_data():
    print("\n" + "=" * 60)
    print("📦 测试 2: 获取样本数据 - 前5条记录")
    print("=" * 60)

    params = {
        "appKey": APP_KEY,
        "page": "1",
        "rows": "5"
    }

    try:
        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.post(API_URL, data=params)
            response.raise_for_status()
            data = response.json()

        if not isinstance(data, dict):
            print(f"⚠️ 返回数据不是字典格式: {type(data)}")
            return False, data

        rows = data.get("data", [])
        print(f"✅ 成功获取 {len(rows)} 条记录\n")

        for i, row in enumerate(rows[:3], 1):
            print(f"--- 记录 {i} ---")
            for key, value in row.items():
                val_str = str(value)[:80] if value else "(空)"
                print(f"   {key}: {val_str}")
            print()

        if len(rows) > 0:
            first_row = rows[0]
            print("📌 第一条记录的所有字段:")
            for key in first_row.keys():
                print(f"   - {key}")

        return True, data
    except Exception as e:
        print(f"❌ 请求失败: {type(e).__name__}: {e}")
        return False, None


async def test_search_specific_company():
    print("\n" + "=" * 60)
    print("🔍 测试 3: 搜索特定公司 - 分页查找")
    print("=" * 60)

    search_name = "腾讯"
    print(f"🎯 搜索关键词: '{search_name}'")

    params = {
        "appKey": APP_KEY,
        "page": "1",
        "rows": "10"
    }

    found_companies = []

    try:
        async with httpx.AsyncClient(timeout=30.0) as client:
            total_response = await client.post(API_URL, data={
                **params,
                "rows": "1"
            })
            total_data = total_response.json()
            total = total_data.get("total", 0)
            print(f"📊 数据库总记录数: {total:,}")

            max_pages = min((total // 10) + 2, 5)
            print(f"📖 将搜索前 {max_pages} 页...")

            for page in range(1, max_pages + 1):
                params["page"] = str(page)
                response = await client.post(API_URL, data=params)
                data = response.json()

                rows = data.get("data", [])
                if not rows:
                    break

                for row in rows:
                    qymc = row.get("QYMC") or row.get("企业名称") or ""
                    if search_name in qymc:
                        found_companies.append(row)
                        print(f"   ✅ 找到: {qymc}")

                        if len(found_companies) >= 3:
                            break

                if len(found_companies) >= 3:
                    break

        print(f"\n🎉 共找到 {len(found_companies)} 家包含'{search_name}'的公司")

        if found_companies:
            company = found_companies[0]
            print("\n📋 首个匹配公司详情:")
            print(f"   企业名称: {company.get('QYMC') or company.get('企业名称')}")
            print(f"   统一社会信用代码: {company.get('TYSHXYDM') or company.get('统一社会信用代码')}")
            print(f"   注册资本: {company.get('ZCZB') or company.get('注册资本')}")
            print(f"   成立日期: {company.get('CLRQ') or company.get('成立日期')}")
            print(f"   企业状态: {company.get('YYZT') or company.get('企业状态')}")
            print(f"   经营范围: {(company.get('JYFW') or company.get('经营范围') or '')[:100]}...")
            print(f"   商事主体类型: {company.get('SSZTLX') or company.get('商事主体类型')}")

        return True, found_companies
    except Exception as e:
        print(f"❌ 搜索失败: {type(e).__name__}: {e}")
        return False, None


async def test_error_scenarios():
    print("\n" + "=" * 60)
    print("⚠️ 测试 4: 异常场景验证")
    print("=" * 60)

    test_cases = [
        ("无效 appKey", {"appKey": "invalid_key_12345", "page": "1", "rows": "1"}),
        ("空参数", {}),
        ("超大页码", {"appKey": APP_KEY, "page": "999999", "rows": "1"}),
        ("负数行数", {"appKey": APP_KEY, "page": "1", "rows": "-1"}),
    ]

    results = []

    for name, params in test_cases:
        print(f"\n🧪 测试场景: {name}")
        print(f"   参数: {params}")

        try:
            async with httpx.AsyncClient(timeout=15.0) as client:
                response = await client.post(API_URL, data=params)
                status_code = response.status_code
                body = response.text[:200]

                print(f"   状态码: {status_code}")
                print(f"   响应: {body[:150]}...")

                if status_code >= 400:
                    print(f"   ✅ 正确返回错误状态码")
                else:
                    print(f"   ⚠️ 未返回预期错误状态码")

                results.append({"name": name, "status": status_code, "handled": True})
        except Exception as e:
            print(f"   ❌ 异常: {type(e).__name__}: {str(e)[:100]}")
            results.append({"name": name, "error": str(e), "handled": True})

    print("\n📊 异常处理总结:")
    for r in results:
        status = "✅" if r.get("handled") else "❌"
        print(f"   {status} {r['name']}")


async def main():
    print("╔══════════════════════════════════════════════════════════╗")
    print("║   深圳市政府商事主体基本信息接口 - 真实集成测试          ║")
    print("║   API URL: https://opendata.sz.gov.cn/api/1564501785/... ║")
    print("╚══════════════════════════════════════════════════════════╝\n")

    results = []

    success, data = await test_basic_connection()
    results.append(("基础连接", success))

    success, sample_data = await test_fetch_sample_data()
    results.append(("样本数据获取", success))

    success, companies = await test_search_specific_company()
    results.append(("公司搜索", success))

    await test_error_scenarios()

    print("\n" + "=" * 60)
    print("🏁 测试总结")
    print("=" * 60)
    passed = sum(1 for _, s in results if s)
    total = len(results)
    print(f"   通过: {passed}/{total}")

    for name, success in results:
        icon = "✅" if success else "❌"
        print(f"   {icon} {name}")

    if passed == total:
        print("\n🎉 所有核心测试通过！接口集成成功！")
    else:
        print("\n⚠️ 部分测试未通过，请检查配置或网络")


if __name__ == "__main__":
    asyncio.run(main())
