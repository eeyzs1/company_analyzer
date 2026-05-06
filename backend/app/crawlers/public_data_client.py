import asyncio
import hashlib
import hmac
import json
import logging
import time
import uuid
from collections import OrderedDict
from typing import Optional
from urllib.parse import quote

import httpx

from app.crawlers.public_data_registry import DataPlatformRegistry, PlatformConfig
from app.crawlers.search_location_resolver import SearchLocationResolver

logger = logging.getLogger(__name__)


class DataCache:
    def __init__(self, max_size: int = 500, ttl_seconds: float = 3600.0):
        self._cache: OrderedDict[str, dict] = OrderedDict()
        self._max_size = max_size
        self._ttl = ttl_seconds
        self._hits = 0
        self._misses = 0

    def get(self, key: str) -> Optional[dict]:
        if key in self._cache:
            entry = self._cache[key]
            if time.time() - entry["timestamp"] < self._ttl:
                self._cache.move_to_end(key)
                self._hits += 1
                logger.debug(f"Cache HIT for key: {key[:30]}...")
                return entry["data"]
            else:
                del self._cache[key]
                self._misses += 1
                return None
        self._misses += 1
        return None

    def set(self, key: str, data: dict):
        if len(self._cache) >= self._max_size:
            self._cache.popitem(last=False)
        self._cache[key] = {"data": data, "timestamp": time.time()}
        logger.debug(f"Cache SET for key: {key[:30]}...")

    def invalidate(self, key: str = None):
        if key:
            self._cache.pop(key, None)
        else:
            self._cache.clear()

    def clear_expired(self):
        now = time.time()
        expired_keys = [k for k, v in self._cache.items() if now - v["timestamp"] >= self._ttl]
        for k in expired_keys:
            del self._cache[k]

    @property
    def stats(self) -> dict:
        total = self._hits + self._misses
        return {
            "size": len(self._cache),
            "max_size": self._max_size,
            "ttl": self._ttl,
            "hits": self._hits,
            "misses": self._misses,
            "hit_rate": f"{(self._hits / total * 100):.1f}%" if total > 0 else "N/A",
        }

    def __len__(self):
        return len(self._cache)


class PublicDataClient:
    def __init__(self, cache_ttl: float = 3600.0, cache_max_size: int = 500):
        self.registry = DataPlatformRegistry()
        self.resolver = SearchLocationResolver()
        self._credentials: dict[str, dict] = {}
        self._cache = DataCache(max_size=cache_max_size, ttl_seconds=cache_ttl)

    def configure_credentials(self, credentials: dict[str, dict]):
        self._credentials = credentials

    def load_credentials_from_env(self):
        from app.config import settings
        if hasattr(settings, "PUBLIC_DATA_CREDENTIALS") and settings.PUBLIC_DATA_CREDENTIALS:
            self._credentials = settings.PUBLIC_DATA_CREDENTIALS

    @property
    def cache_stats(self) -> dict:
        return self._cache.stats

    def clear_cache(self):
        self._cache.invalidate()

    def _make_cache_key(self, company_name: str, platform_code: str) -> str:
        raw_key = f"{platform_code}:{company_name}"
        return hashlib.md5(raw_key.encode("utf-8")).hexdigest()

    async def fetch_company_info(self, company_name: str, location_hint: dict = None) -> dict:
        location = location_hint
        if not location or not location.get("code"):
            location = await self.resolver.resolve_async(company_name)

        if not location.get("code"):
            logger.warning(f"Cannot resolve location for '{company_name}', skipping public data fetch")
            return {"company_name": company_name, "sources": [], "public_data": {}}

        province_code = location["code"]
        city = location.get("city")

        platforms = self.registry.get_platforms_for_location(province_code, city)
        if not platforms:
            logger.warning(f"No public data platform found for {location.get('province')}/{city}")
            return {"company_name": company_name, "sources": [], "public_data": {}}

        all_results = {}
        for platform in platforms:
            cache_key = self._make_cache_key(company_name, platform.code)
            cached_result = self._cache.get(cache_key)

            if cached_result is not None:
                logger.info(f"Using cached result for '{company_name}' on {platform.platform_name}")
                all_results[platform.code] = cached_result
                continue

            cred = self._credentials.get(platform.code) or self._credentials.get(province_code)
            if not cred:
                logger.info(
                    f"No credentials configured for {platform.platform_name} ({platform.code}). "
                    f"Please register at {platform.platform_url} and add credentials to .env"
                )
                continue

            try:
                result = await self._query_platform(platform, company_name, cred)
                if result:
                    all_results[platform.code] = result
                    self._cache.set(cache_key, result)
            except Exception as e:
                logger.warning(f"Failed to query {platform.platform_name}: {e}")

        merged = self._merge_results(all_results, company_name)
        merged["resolved_location"] = location
        return merged

    async def _query_platform(
        self, platform: PlatformConfig, company_name: str, credentials: dict
    ) -> Optional[dict]:
        if platform.auth_type == "hmac":
            return await self._query_hmac_platform(platform, company_name, credentials)
        elif platform.auth_type == "sign":
            return await self._query_sign_platform(platform, company_name, credentials)
        elif platform.auth_type == "appkey":
            return await self._query_appkey_platform(platform, company_name, credentials)
        elif platform.auth_type == "token":
            return await self._query_token_platform(platform, company_name, credentials)
        elif platform.auth_type == "key":
            return await self._query_key_platform(platform, company_name, credentials)
        else:
            logger.warning(f"Unsupported auth type: {platform.auth_type}")
            return None

    async def _query_hmac_platform(
        self, platform: PlatformConfig, company_name: str, credentials: dict
    ) -> Optional[dict]:
        client_id = credentials.get("client_id", "")
        secret_key = credentials.get("secret_key", "")
        if not client_id or not secret_key:
            logger.warning(f"Missing client_id or secret_key for {platform.platform_name}")
            return None

        timestamp = str(int(time.time()))
        nonce = str(uuid.uuid4())[:16]
        sign_str = f"{client_id}{timestamp}{nonce}"
        signature = hmac.new(
            secret_key.encode("utf-8"),
            sign_str.encode("utf-8"),
            hashlib.sha256,
        ).hexdigest().upper()

        url = f"{platform.api_base}{platform.api_path}"
        headers = {
            "X-Client-Id": client_id,
            "X-Timestamp": timestamp,
            "X-Nonce": nonce,
            "X-Signature": signature,
            "Accept": "application/json",
        }
        params = {"name": company_name}

        return await self._do_request(url, headers=headers, params=params)

    async def _query_sign_platform(
        self, platform: PlatformConfig, company_name: str, credentials: dict
    ) -> Optional[dict]:
        app_id = credentials.get("app_id", platform.app_id or "")
        app_secret = credentials.get("app_secret", "")
        if not app_id or not app_secret:
            logger.warning(f"Missing app_id or app_secret for {platform.platform_name}")
            return None

        timestamp = str(int(time.time() * 1000))
        nonce = str(uuid.uuid4())[:16]

        sign_content = f"{app_id}{timestamp}{nonce}{app_secret}"
        sign = hashlib.md5(sign_content.encode("utf-8")).hexdigest()

        biz_content = json.dumps({"name": company_name}, ensure_ascii=False)

        param = json.dumps({
            "app_id": app_id,
            "interface_id": platform.interface_id or credentials.get("interface_id", ""),
            "version": "1.0.0",
            "charset": "utf-8",
            "timestamp": timestamp,
            "origin": "0",
            "sign": sign,
            "biz_content": biz_content,
        }, ensure_ascii=False)

        url = platform.api_base
        params = {"param": param}

        return await self._do_request(url, params=params)

    async def _query_appkey_platform(
        self, platform: PlatformConfig, company_name: str, credentials: dict
    ) -> Optional[dict]:
        app_key = credentials.get("app_key", "")
        api_id = credentials.get("api_id", "")
        if not app_key:
            logger.warning(f"Missing app_key for {platform.platform_name}")
            return None

        if platform.code == "gd_sz":
            return await self._query_sz_platform(platform, company_name, app_key, api_id)

        url = f"{platform.api_base}{platform.api_path}"
        params = {
            "appKey": app_key,
            "page": "1",
            "rows": "10",
        }

        result = await self._do_request(url, params=params)
        if result and isinstance(result, dict):
            rows = result.get("data", [])
            for row in rows:
                qymc = row.get("QYMC") or row.get("企业名称") or ""
                if company_name in qymc or qymc in company_name:
                    return self._normalize_sz_data(row)
        return result

    async def _query_sz_platform(
        self, platform: PlatformConfig, company_name: str, app_key: str, api_id: str
    ) -> Optional[dict]:
        if not api_id:
            logger.warning(f"Missing api_id for {platform.platform_name}, please configure api_id from your interface URL")
            return None

        url = f"{platform.api_base}/{api_id}{platform.api_path}"

        total_result = await self._do_request(url, params={
            "appKey": app_key,
            "page": "1",
            "rows": "1",
        }, method="POST")
        if not total_result or not isinstance(total_result, dict):
            return None

        total = total_result.get("total", 0)
        if total <= 0:
            return None

        page_size = 200
        max_search_time = 15.0
        max_concurrent = 5

        import time as _time
        start_time = _time.time()

        max_pages = min((total // page_size) + 2, 50)
        search_tasks = []
        found_result = [None]
        stop_event = [False]

        async def search_page(page_num: int):
            if stop_event[0] or (_time.time() - start_time > max_search_time):
                return None

            params = {
                "appKey": app_key,
                "page": str(page_num),
                "rows": str(page_size),
            }

            try:
                result = await self._do_request(url, params=params, method="POST")
                if not result or not isinstance(result, dict):
                    return None

                rows = result.get("data", [])
                for row in rows:
                    qymc = (row.get("QYMC") or row.get("企业名称") or "").strip()
                    if self._match_company_name(company_name, qymc):
                        stop_event[0] = True
                        found_result[0] = self._normalize_sz_data(row)
                        logger.info(f"Found company '{qymc}' on page {page_num}")
                        return found_result[0]

                return None
            except Exception as e:
                logger.debug(f"Error searching page {page_num}: {e}")
                return None

        batch_start = 1
        while batch_start <= max_pages and not found_result[0] and (_time.time() - start_time < max_search_time):
            batch_end = min(batch_start + max_concurrent - 1, max_pages)
            batch_pages = list(range(batch_start, batch_end + 1))

            tasks = [search_page(p) for p in batch_pages]
            await asyncio.gather(*tasks, return_exceptions=True)

            batch_start = batch_end + 1

        elapsed = _time.time() - start_time
        if found_result[0]:
            logger.info(f"Company '{company_name}' found in {elapsed:.2f}s")
            return found_result[0]

        logger.info(f"Company '{company_name}' not found in {platform.platform_name} data (searched in {elapsed:.2f}s)")
        return None

    @staticmethod
    def _match_company_name(query: str, target: str) -> bool:
        if not query or not target:
            return False

        query_clean = query.strip().replace(" ", "").replace("（", "(").replace("）", ")").replace("有限公司", "").replace("股份有限公司", "")
        target_clean = target.strip().replace(" ", "")

        if query == target or query in target or target in query:
            return True

        if len(query_clean) >= 4 and query_clean in target_clean:
            return True

        query_parts = query_clean.replace("(", " ").replace(")", " ").split()
        matched_parts = sum(1 for p in query_parts if len(p) >= 2 and p in target_clean)
        if len(query_parts) >= 2 and matched_parts >= min(len(query_parts), 2):
            return True

        return False

    async def _query_token_platform(
        self, platform: PlatformConfig, company_name: str, credentials: dict
    ) -> Optional[dict]:
        token = credentials.get("token", "")
        if not token:
            logger.warning(f"Missing token for {platform.platform_name}")
            return None

        url = f"{platform.api_base}/search"
        headers = {"Authorization": f"Bearer {token}", "Accept": "application/json"}
        params = {"name": company_name}

        return await self._do_request(url, headers=headers, params=params)

    async def _query_key_platform(
        self, platform: PlatformConfig, company_name: str, credentials: dict
    ) -> Optional[dict]:
        key = credentials.get("key", "")
        if not key:
            logger.warning(f"Missing key for {platform.platform_name}")
            return None

        url = f"{platform.api_base}/userApply.jsp"
        params = {"key": key}

        return await self._do_request(url, params=params)

    async def _do_request(
        self,
        url: str,
        headers: Optional[dict] = None,
        params: Optional[dict] = None,
        method: str = "GET",
    ) -> Optional[dict]:
        try:
            async with httpx.AsyncClient(
                headers=headers or {},
                follow_redirects=True,
                timeout=30.0,
            ) as client:
                if method.upper() == "POST":
                    response = await client.post(url, data=params)
                else:
                    response = await client.get(url, params=params)
                response.raise_for_status()
                return response.json()
        except httpx.HTTPStatusError as e:
            logger.warning(f"HTTP error {e.response.status_code} from {url}")
            return None
        except httpx.TimeoutException:
            logger.warning(f"Timeout requesting {url}")
            return None
        except json.JSONDecodeError:
            logger.warning(f"Invalid JSON response from {url}")
            return None
        except Exception as e:
            logger.warning(f"Request failed for {url}: {e}")
            return None

    _STATUS_MAP = {
        "1": "在业", "2": "存续", "3": "迁出", "4": "注销",
        "5": "吊销", "6": "停业", "7": "清算", "8": "撤销",
        "9": "非正常户", "10": "待迁入", "11": "歇业",
        "12": "除名", "13": "责令关闭", "14": "破产", "15": "解散",
    }

    _INDUSTRY_CATEGORY_MAP = {
        "A": "农、林、牧、渔业", "B": "采矿业", "C": "制造业",
        "D": "电力、热力、燃气及水生产和供应业", "E": "建筑业",
        "F": "批发和零售业", "G": "交通运输、仓储和邮政业",
        "H": "住宿和餐饮业", "I": "信息传输、软件和信息技术服务业",
        "J": "金融业", "K": "房地产业", "L": "租赁和商务服务业",
        "M": "科学研究和技术服务业", "N": "水利、环境和公共设施管理业",
        "O": "居民服务、修理和其他服务业", "P": "教育",
        "Q": "卫生和社会工作", "R": "文化、体育和娱乐业",
        "S": "公共管理、社会保障和社会组织", "T": "国际组织",
    }

    def _normalize_sz_data(self, row: dict) -> dict:
        def clean_date(val):
            if not val:
                return None
            val_str = str(val).strip()
            if len(val_str) >= 10:
                return val_str[:10]
            return val_str

        def map_status(code):
            if code is None or str(code).strip() == "":
                return None
            code_str = str(code).strip()
            return self._STATUS_MAP.get(code_str, code_str)

        def map_industry_category(code):
            if not code or str(code).strip() == "":
                return None
            return self._INDUSTRY_CATEGORY_MAP.get(str(code).upper(), str(code))

        return {
            "company_name": row.get("QYMC") or row.get("企业名称"),
            "unified_social_credit_code": row.get("TYSHXYDM") or row.get("统一社会信用代码"),
            "organization_code": row.get("ZZJGDM") or row.get("组织机构代码"),
            "registered_capital": row.get("ZCZB") or row.get("注册资本"),
            "capital_currency": row.get("BIZHONG"),
            "founded_date": clean_date(row.get("CLRQ") or row.get("成立日期")),
            "approval_date": clean_date(row.get("HZRQ")),
            "operating_status": map_status(row.get("YYZT") or row.get("企业状态")),
            "business_scope": row.get("JYFW") or row.get("经营范围"),
            "registered_address": row.get("JYCS") or row.get("经营场所"),
            "industry_code": row.get("HYDM") or row.get("行业代码"),
            "industry_category": map_industry_category(row.get("HYML")) or row.get("行业门类"),
            "company_type": row.get("SSZTLX") or row.get("商事主体类型"),
            "registration_number": row.get("ZCH") or row.get("注册号"),
        }

    def _merge_results(self, results: dict, company_name: str) -> dict:
        merged = {
            "company_name": company_name,
            "legal_representative": None,
            "registered_capital": None,
            "founded_date": None,
            "business_scope": None,
            "operating_status": None,
            "industry": None,
            "unified_social_credit_code": None,
            "registered_address": None,
            "company_type": None,
            "sources": list(results.keys()),
            "public_data": {},
        }

        for source_code, data in results.items():
            if not data or not isinstance(data, dict):
                continue

            merged["public_data"][source_code] = data

            if not merged["company_name"] and data.get("company_name"):
                merged["company_name"] = data["company_name"]
            if not merged["legal_representative"] and data.get("legal_representative"):
                merged["legal_representative"] = data["legal_representative"]
            if not merged["registered_capital"] and data.get("registered_capital"):
                merged["registered_capital"] = data["registered_capital"]
            if not merged["founded_date"] and data.get("founded_date"):
                merged["founded_date"] = data["founded_date"]
            if not merged["business_scope"] and data.get("business_scope"):
                merged["business_scope"] = data["business_scope"]
            if not merged["operating_status"] and data.get("operating_status"):
                merged["operating_status"] = data["operating_status"]
            if not merged["industry"] and (data.get("industry") or data.get("industry_category")):
                merged["industry"] = data.get("industry") or data.get("industry_category")
            if not merged["unified_social_credit_code"] and data.get("unified_social_credit_code"):
                merged["unified_social_credit_code"] = data["unified_social_credit_code"]
            if not merged["registered_address"] and data.get("registered_address"):
                merged["registered_address"] = data["registered_address"]
            if not merged["company_type"] and data.get("company_type"):
                merged["company_type"] = data["company_type"]

        return merged
