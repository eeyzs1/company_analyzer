import json
import logging
from typing import Optional

from openai import AsyncOpenAI

from app.config import settings

logger = logging.getLogger(__name__)


class LLMClient:
    def __init__(self):
        self._openai_client: Optional[AsyncOpenAI] = None
        self._provider = settings.LLM_PROVIDER
        self._log_config()

    def _log_config(self):
        api_key = settings.OPENAI_API_KEY
        base_url = settings.OPENAI_API_BASE
        model = settings.OPENAI_MODEL

        if api_key:
            masked = api_key[:10] + "..." + api_key[-5:] if len(api_key) > 20 else "***"
            logger.info(f"LLM configured: provider={self._provider}, base_url={base_url}, model={model}, key={masked}")
        else:
            logger.warning(
                "No LLM API key configured! "
                "Options: 1) Set OPENAI_API_KEY in .env  "
                "2) Use Volcengine Doubao (free): https://console.volcengine.com/ark  "
                "3) Use DeepSeek (cheap): https://platform.deepseek.com/  "
                "4) Use Ollama (local free): https://ollama.com/"
            )

    def _get_openai_client(self) -> AsyncOpenAI:
        if self._openai_client is None:
            api_key = settings.OPENAI_API_KEY
            base_url = settings.OPENAI_API_BASE

            if not api_key:
                raise ValueError(
                    "No LLM API key found! Please configure one of:\n"
                    "  1. Create .env file with OPENAI_API_KEY=your-key\n"
                    "  2. Volcengine Doubao (free tier): OPENAI_API_BASE=https://ark.cn-beijing.volces.com/api/v3 OPENAI_MODEL=doubao-1-5-pro-32k-250115\n"
                    "  3. DeepSeek (very cheap): OPENAI_API_BASE=https://api.deepseek.com/v1 OPENAI_MODEL=deepseek-chat\n"
                    "  4. Ollama (local, free): OPENAI_API_BASE=http://localhost:11434/v1 OPENAI_MODEL=llama3 OPENAI_API_KEY=ollama\n"
                    "  5. Any OpenAI-compatible API endpoint"
                )

            self._openai_client = AsyncOpenAI(
                api_key=api_key,
                base_url=base_url,
            )
        return self._openai_client

    async def chat(self, prompt: str) -> Optional[str]:
        if self._provider == "openai":
            return await self._call_openai(prompt)
        elif self._provider == "claude":
            return await self._call_claude(prompt)
        return None

    async def _call_openai(self, prompt: str) -> Optional[str]:
        client = self._get_openai_client()

        try:
            response = await client.chat.completions.create(
                model=settings.OPENAI_MODEL,
                messages=[
                    {
                        "role": "system",
                        "content": "你是一个专业的公司分析顾问，请基于提供的数据进行客观中立的分析。始终以JSON格式返回结果。",
                    },
                    {"role": "user", "content": prompt},
                ],
                temperature=0.3,
            )
            return response.choices[0].message.content
        except Exception as e:
            logger.error(f"LLM API call failed (base_url={settings.OPENAI_API_BASE}, model={settings.OPENAI_MODEL}): {e}")
            raise

    async def _call_claude(self, prompt: str) -> Optional[str]:
        if not settings.CLAUDE_API_KEY:
            raise ValueError(
                "CLAUDE_API_KEY is not configured. "
                "Please set it in .env file or environment variables."
            )

        import httpx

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
                            {
                                "role": "user",
                                "content": f"你是一个专业的公司分析顾问，请基于提供的数据进行客观中立的分析。始终以JSON格式返回结果。\n\n{prompt}",
                            },
                        ],
                    },
                )
                response.raise_for_status()
                data = response.json()
                return data["content"][0]["text"]
        except Exception as e:
            logger.error(f"Claude API call failed: {e}")
            raise


llm_client = LLMClient()
