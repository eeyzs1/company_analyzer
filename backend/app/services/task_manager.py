import asyncio
from datetime import datetime, timezone
from typing import Optional

from sqlalchemy import select, update

from app.database import async_session
from app.models.models import (
    Company,
    CrawlTask,
    CrawlResult,
    Analysis,
    AnalysisDimension,
)
from app.crawlers.business_crawler import BusinessCrawler
from app.crawlers.news_crawler import NewsCrawler
from app.crawlers.job_crawler import JobCrawler
from app.crawlers.review_crawler import ReviewCrawler


class TaskManager:
    def __init__(self):
        self._tasks: dict[int, asyncio.Task] = {}
        self._progress: dict[int, dict] = {}

    async def start_crawl(self, company_id: int, company_name: str) -> list[int]:
        task_ids = []

        async with async_session() as session:
            for source in ["business", "news", "job", "review"]:
                crawl_task = CrawlTask(
                    company_id=company_id,
                    source=source,
                    status="pending",
                )
                session.add(crawl_task)
                await session.flush()
                task_ids.append(crawl_task.id)

            await session.commit()

        self._progress[company_id] = {
            "phase": "crawling",
            "current": 0,
            "total": 4,
            "percentage": 0,
        }

        task = asyncio.create_task(
            self._run_crawl_pipeline(company_id, company_name, task_ids)
        )
        self._tasks[company_id] = task

        return task_ids

    async def _run_crawl_pipeline(
        self, company_id: int, company_name: str, task_ids: list[int]
    ):
        crawlers = {
            "business": BusinessCrawler(),
            "news": NewsCrawler(),
            "job": JobCrawler(),
            "review": ReviewCrawler(),
        }

        try:
            results = await asyncio.gather(
                *[
                    self._run_single_crawl(company_id, company_name, source, crawler, task_id)
                    for (source, crawler), task_id in zip(crawlers.items(), task_ids)
                ],
                return_exceptions=True,
            )

            completed = sum(1 for r in results if not isinstance(r, Exception))
            self._progress[company_id] = {
                "phase": "crawling",
                "current": completed,
                "total": 4,
                "percentage": int(completed / 4 * 100),
            }
        finally:
            for crawler in crawlers.values():
                try:
                    await crawler.close()
                except Exception:
                    pass

    async def _run_single_crawl(
        self,
        company_id: int,
        company_name: str,
        source: str,
        crawler,
        task_id: int,
    ):
        async with async_session() as session:
            await session.execute(
                update(CrawlTask)
                .where(CrawlTask.id == task_id)
                .values(status="running", started_at=datetime.now(timezone.utc))
            )
            await session.commit()

        try:
            result_data = await crawler.crawl(company_name)

            async with async_session() as session:
                crawl_result = CrawlResult(
                    task_id=task_id,
                    source=source,
                    raw_data=result_data,
                )
                session.add(crawl_result)

                await session.execute(
                    update(CrawlTask)
                    .where(CrawlTask.id == task_id)
                    .values(
                        status="completed",
                        completed_at=datetime.now(timezone.utc),
                    )
                )
                await session.commit()

            progress = self._progress.get(company_id, {})
            current = progress.get("current", 0) + 1
            total = progress.get("total", 4)
            self._progress[company_id] = {
                "phase": "crawling",
                "current": current,
                "total": total,
                "percentage": int(current / total * 100),
            }

        except Exception as e:
            async with async_session() as session:
                await session.execute(
                    update(CrawlTask)
                    .where(CrawlTask.id == task_id)
                    .values(
                        status="failed",
                        completed_at=datetime.now(timezone.utc),
                    )
                )
                await session.commit()

    async def start_analysis(self, company_id: int, mode: str = "quick", analysis_id: Optional[int] = None) -> int:
        if analysis_id is None:
            async with async_session() as session:
                analysis = Analysis(
                    company_id=company_id,
                    mode=mode,
                    status="pending",
                )
                session.add(analysis)
                await session.flush()
                analysis_id = analysis.id
                await session.commit()

        self._progress[f"analysis_{analysis_id}"] = {
            "phase": "analyzing",
            "percentage": 0,
        }

        task = asyncio.create_task(
            self._run_analysis_pipeline(analysis_id, company_id, mode)
        )
        self._tasks[f"analysis_{analysis_id}"] = task

        return analysis_id

    async def _run_analysis_pipeline(
        self, analysis_id: int, company_id: int, mode: str
    ):
        from app.services.analysis_service import AnalysisService

        self._progress[f"analysis_{analysis_id}"] = {
            "phase": "analyzing",
            "percentage": 10,
        }

        try:
            service = AnalysisService()
            await service.run_analysis(analysis_id, company_id, mode)

            self._progress[f"analysis_{analysis_id}"] = {
                "phase": "completed",
                "percentage": 100,
            }
        except Exception as e:
            async with async_session() as session:
                await session.execute(
                    update(Analysis)
                    .where(Analysis.id == analysis_id)
                    .values(status="failed")
                )
                await session.commit()

            self._progress[f"analysis_{analysis_id}"] = {
                "phase": "failed",
                "percentage": 0,
            }

    def get_progress(self, task_key) -> dict:
        return self._progress.get(task_key, {
            "phase": "unknown",
            "percentage": 0,
        })


task_manager = TaskManager()
