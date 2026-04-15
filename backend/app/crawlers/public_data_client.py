import hashlib
import hmac
import json
import logging
import time
import uuid
from typing import Optional
from urllib.parse import quote

import httpx

from app.crawlers.public_data_registry import DataPlatformRegistry, PlatformConfig
from app.crawlers.search_location_resolver import SearchLocationResolver

logger = logging.getLogger(__name__)


class PublicDataClient:
    def __init__(self):
        self.registry = DataPlatformRegistry()
        self.resolver = SearchLocationResolver()
        self._credentials: dict[str, dict] = {}

    def configure_credentials(self, credentials: dict[str, dict]):
        self._credentials = credentials

    def load_credentials_from_env(self):
        from app.config import settings
        if hasattr(settings, "PUBLIC_DATA_CREDENTIALS") and settings.PUBLIC_DATA_CREDENTIALS:
            self._credentials = settings.PUBLIC_DATA_CREDENTIALS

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
        })
        if not total_result or not isinstance(total_result, dict):
            return None

        total = total_result.get("total", 0)
        if total <= 0:
            return None

        page_size = 100
        max_pages = 20

        for page in range(1, min((total // page_size) + 2, max_pages + 1)):
            params = {
                "appKey": app_key,
                "page": str(page),
                "rows": str(page_size),
            }

            result = await self._do_request(url, params=params)
            if not result or not isinstance(result, dict):
                continue

            rows = result.get("data", [])
            if not rows:
                break

            for row in rows:
                qymc = (row.get("QYMC") or row.get("企业名称") or "").strip()
                if company_name in qymc or qymc in company_name:
                    logger.info(f"Found company '{qymc}' on page {page}")
                    return self._normalize_sz_data(row)

        logger.info(f"Company '{company_name}' not found in {platform.platform_name} data")
        return None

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
    ) -> Optional[dict]:
        try:
            async with httpx.AsyncClient(
                headers=headers or {},
                follow_redirects=True,
                timeout=30.0,
            ) as client:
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

    def _normalize_sz_data(self, row: dict) -> dict:
        return {
            "company_name": row.get("QYMC") or row.get("企业名称"),
            "unified_social_credit_code": row.get("TYSHXYDM") or row.get("统一社会信用代码"),
            "registered_capital": row.get("ZCZB") or row.get("注册资本"),
            "founded_date": row.get("CLRQ") or row.get("成立日期"),
            "operating_status": row.get("YYZT") or row.get("企业状态"),
            "business_scope": row.get("JYFW") or row.get("经营范围"),
            "registered_address": row.get("JYCS") or row.get("经营场所"),
            "industry_code": row.get("HYDM") or row.get("行业代码"),
            "industry_category": row.get("HYML") or row.get("行业门类"),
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
