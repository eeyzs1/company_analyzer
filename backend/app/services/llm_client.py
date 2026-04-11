import json
from typing import Optional

import httpx

from app.config import settings


class LLMClient:
    async def chat(self, prompt: str) -> Optional[str]:
        if settings.LLM_PROVIDER == "openai":
            return await self._call_openai(prompt)
        elif settings.LLM_PROVIDER == "claude":
            return await self._call_claude(prompt)
        return None

    async def _call_openai(self, prompt: str) -> Optional[str]:
        if not settings.OPENAI_API_KEY:
            return self._mock_response(prompt)

        try:
            async with httpx.AsyncClient(timeout=120.0) as client:
                response = await client.post(
                    f"{settings.OPENAI_API_BASE}/chat/completions",
                    headers={
                        "Authorization": f"Bearer {settings.OPENAI_API_KEY}",
                        "Content-Type": "application/json",
                    },
                    json={
                        "model": settings.OPENAI_MODEL,
                        "messages": [
                            {
                                "role": "system",
                                "content": "你是一个专业的公司分析顾问，请基于提供的数据进行客观中立的分析。始终以JSON格式返回结果。",
                            },
                            {"role": "user", "content": prompt},
                        ],
                        "temperature": 0.3,
                    },
                )
                response.raise_for_status()
                data = response.json()
                return data["choices"][0]["message"]["content"]
        except (httpx.HTTPError, KeyError, IndexError):
            return self._mock_response(prompt)

    async def _call_claude(self, prompt: str) -> Optional[str]:
        if not settings.CLAUDE_API_KEY:
            return self._mock_response(prompt)

        try:
            async with httpx.AsyncClient(timeout=120.0) as client:
                response = await client.post(
                    f"{settings.CLAUDE_API_BASE}/messages",
                    headers={
                        "x-api-key": settings.CLAUDE_API_KEY,
                        "anthropic-version": "2023-06-01",
                        "Content-Type": "application/json",
                    },
                    json={
                        "model": settings.CLAUDE_MODEL,
                        "max_tokens": 2000,
                        "messages": [
                            {"role": "user", "content": prompt},
                        ],
                    },
                )
                response.raise_for_status()
                data = response.json()
                return data["content"][0]["text"]
        except (httpx.HTTPError, KeyError, IndexError):
            return self._mock_response(prompt)

    def _mock_response(self, prompt: str) -> str:
        return json.dumps({
            "summary": "基于可用数据的初步分析，该公司整体运营正常。",
            "key_findings": [
                "公司经营状态正常",
                "业务范围覆盖主要领域",
                "需关注行业竞争态势",
            ],
            "evidence": [],
            "risk_level": "medium",
        })


llm_client = LLMClient()
