import pytest
import time
from unittest.mock import AsyncMock, MagicMock, patch

from app.crawlers.public_data_client import PublicDataClient, DataCache


class TestDataCache:
    def test_cache_set_and_get(self):
        cache = DataCache(max_size=10, ttl_seconds=60)
        cache.set("key1", {"name": "test"})
        result = cache.get("key1")
        assert result == {"name": "test"}

    def test_cache_miss_returns_none(self):
        cache = DataCache()
        assert cache.get("nonexistent") is None

    def test_cache_ttl_expiration(self):
        cache = DataCache(max_size=10, ttl_seconds=0.1)
        cache.set("key1", {"data": "test"})
        result = cache.get("key1")
        assert result is not None

        time.sleep(0.15)
        expired = cache.get("key1")
        assert expired is None

    def test_cache_max_size_eviction(self):
        cache = DataCache(max_size=3, ttl_seconds=60)
        cache.set("key1", {"data": 1})
        cache.set("key2", {"data": 2})
        cache.set("key3", {"data": 3})
        assert len(cache) == 3

        cache.set("key4", {"data": 4})
        assert len(cache) == 3
        assert cache.get("key1") is None
        assert cache.get("key4") is not None

    def test_cache_lru_ordering(self):
        cache = DataCache(max_size=3, ttl_seconds=60)
        cache.set("a", 1)
        cache.set("b", 2)
        cache.set("c", 3)

        cache.get("a")
        cache.set("d", 4)

        assert cache.get("a") is not None
        assert cache.get("b") is None

    def test_cache_invalidate_key(self):
        cache = DataCache()
        cache.set("key1", {"data": 1})
        cache.set("key2", {"data": 2})

        cache.invalidate("key1")
        assert cache.get("key1") is None
        assert cache.get("key2") is not None

    def test_cache_invalidate_all(self):
        cache = DataCache()
        cache.set("key1", {"data": 1})
        cache.set("key2", {"data": 2})

        cache.invalidate()
        assert len(cache) == 0

    def test_cache_clear_expired(self):
        cache = DataCache(ttl_seconds=0.05)
        cache.set("fresh", {"data": 1})
        time.sleep(0.08)
        cache.set("newer", {"data": 2})
        cache.clear_expired()

        assert cache.get("fresh") is None
        assert cache.get("newer") is not None

    def test_cache_stats(self):
        cache = DataCache()

        cache.get("miss1")
        cache.get("miss2")
        cache.set("hit_key", {"data": 1})
        cache.get("hit_key")

        stats = cache.stats
        assert stats["hits"] == 1
        assert stats["misses"] == 2
        assert "hit_rate" in stats
        assert "size" in stats


class TestPublicDataClientCaching:
    @pytest.fixture
    def client(self):
        return PublicDataClient(cache_ttl=3600, cache_max_size=100)

    def test_client_has_cache(self, client):
        assert hasattr(client, '_cache')
        assert isinstance(client._cache, DataCache)

    def test_clear_cache_method(self, client):
        client._cache.set("test", {"data": 1})
        client.clear_cache()
        assert len(client._cache) == 0

    def test_cache_stats_property(self, client):
        stats = client.cache_stats
        assert "hits" in stats
        assert "misses" in stats

    def test_make_cache_key_deterministic(self, client):
        key1 = client._make_cache_key("腾讯科技", "gd_sz")
        key2 = client._make_cache_key("腾讯科技", "gd_sz")
        assert key1 == key2

    def test_make_cache_key_differs_by_platform(self, client):
        key1 = client._make_cache_key("腾讯科技", "gd_sz")
        key2 = client._make_cache_key("腾讯科技", "gd")
        assert key1 != key2

    def test_make_cache_key_differs_by_company(self, client):
        key1 = client._make_cache_key("腾讯科技", "gd_sz")
        key2 = client._make_cache_key("华为技术", "gd_sz")
        assert key1 != key2

    @pytest.mark.asyncio
    async def test_fetch_uses_cache_on_second_call(self, client):
        client.configure_credentials({
            "gd_sz": {
                "app_key": "test_key",
                "api_id": "1234567890"
            }
        })

        mock_result = {
            "company_name": "测试公司",
            "operating_status": "存续"
        }

        call_count = [0]

        async def mock_query(platform, name, cred):
            call_count[0] += 1
            return mock_result

        with patch.object(client, '_query_platform', side_effect=mock_query), \
             patch.object(client.resolver, 'resolve_async', return_value={"code": "gd", "city": "深圳市"}):

            result1 = await client.fetch_company_info("测试公司")
            result2 = await client.fetch_company_info("测试公司")

        assert call_count[0] == 1
        assert result1 == result2
        assert client.cache_stats["hits"] >= 1

    @pytest.mark.asyncio
    async def test_cache_bypass_on_different_names(self, client):
        client.configure_credentials({"gd_sz": {"app_key": "k", "api_id": "i"}})

        call_count = [0]

        async def mock_query(platform, name, cred):
            call_count[0] += 1
            return {"company_name": name}

        with patch.object(client, '_query_platform', side_effect=mock_query), \
             patch.object(client.resolver, 'resolve_async', return_value={"code": "gd", "city": "深圳市"}):

            await client.fetch_company_info("公司A")
            await client.fetch_company_info("公司B")

        assert call_count[0] == 2

    @pytest.mark.asyncio
    async def test_cache_invalidation_works(self, client):
        client.configure_credentials({"gd_sz": {"app_key": "k", "api_id": "i"}})

        call_count = [0]

        async def mock_query(platform, name, cred):
            call_count[0] += 1
            return {"company_name": name}

        with patch.object(client, '_query_platform', side_effect=mock_query), \
             patch.object(client.resolver, 'resolve_async', return_value={"code": "gd", "city": "深圳市"}):

            await client.fetch_company_info("公司A")
            client.clear_cache()
            await client.fetch_company_info("公司A")

        assert call_count[0] == 2


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
