import json
from datetime import datetime, timezone
from typing import Optional

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import async_session
from app.models.models import (
    Analysis,
    AnalysisDimension,
    CrawlResult,
    CrawlTask,
    Company,
)
from app.services.llm_client import llm_client
from app.services.prompts.dimensions import (
    DIMENSION_PROMPTS,
    QUICK_DIMENSIONS,
    DEEP_DIMENSIONS,
)


class AnalysisService:
    async def run_analysis(self, analysis_id: int, company_id: int, mode: str):
        async with async_session() as session:
            await session.execute(
                update(Analysis)
                .where(Analysis.id == analysis_id)
                .values(status="running")
            )
            await session.commit()

        crawl_data = await self._collect_crawl_data(company_id)

        dimensions = QUICK_DIMENSIONS if mode == "quick" else DEEP_DIMENSIONS

        for dim_key in dimensions:
            try:
                result = await self._analyze_dimension(dim_key, crawl_data, mode)
                if result:
                    await self._save_dimension(analysis_id, dim_key, result)
            except Exception:
                continue

        async with async_session() as session:
            await session.execute(
                update(Analysis)
                .where(Analysis.id == analysis_id)
                .values(status="completed")
            )
            await session.commit()

    async def _collect_crawl_data(self, company_id: int) -> dict:
        data = {}
        async with async_session() as session:
            result = await session.execute(
                select(CrawlResult)
                .join(CrawlTask)
                .where(CrawlTask.company_id == company_id)
            )
            crawl_results = result.scalars().all()

            for cr in crawl_results:
                data[cr.source] = cr.raw_data

            company_result = await session.execute(
                select(Company).where(Company.id == company_id)
            )
            company = company_result.scalar_one_or_none()
            if company:
                data["company"] = {
                    "name": company.name,
                    "industry": company.industry,
                    "scale": company.scale,
                    "founded_date": company.founded_date,
                    "operating_status": company.operating_status,
                }

        return data

    async def _analyze_dimension(
        self, dimension_key: str, crawl_data: dict, mode: str
    ) -> Optional[dict]:
        dim_config = DIMENSION_PROMPTS.get(dimension_key)
        if not dim_config:
            return None

        prompt_template = dim_config.get(mode, dim_config.get("quick"))
        prompt = prompt_template.format(data=json.dumps(crawl_data, ensure_ascii=False, default=str))

        response = await llm_client.chat(prompt)
        if not response:
            return None

        try:
            result = json.loads(response)
            return result
        except json.JSONDecodeError:
            return {
                "summary": response[:200] if response else "分析完成",
                "key_findings": [],
                "evidence": [],
                "risk_level": "medium",
            }

    async def _save_dimension(
        self, analysis_id: int, dimension_key: str, result: dict
    ):
        dim_config = DIMENSION_PROMPTS.get(dimension_key, {})

        async with async_session() as session:
            dimension = AnalysisDimension(
                analysis_id=analysis_id,
                dimension_name=dim_config.get("name", dimension_key),
                score=None,
                risk_level=result.get("risk_level", "medium"),
                summary=result.get("summary", ""),
                key_findings=result.get("key_findings", []),
                evidence=result.get("evidence", []),
            )
            session.add(dimension)
            await session.commit()
