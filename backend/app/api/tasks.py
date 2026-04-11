from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.database import get_db
from app.models.models import CrawlTask, Analysis
from app.services.task_manager import task_manager

router = APIRouter(prefix="/api/tasks", tags=["tasks"])


@router.get("/{task_id}/status")
async def get_task_status(task_id: int, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(CrawlTask).where(CrawlTask.id == task_id))
    task = result.scalar_one_or_none()

    if not task:
        raise HTTPException(status_code=404, detail="Task not found")

    progress = task_manager.get_progress(task.company_id)

    return {
        "task_id": task.id,
        "company_id": task.company_id,
        "source": task.source,
        "status": task.status,
        "started_at": task.started_at.isoformat() if task.started_at else None,
        "completed_at": task.completed_at.isoformat() if task.completed_at else None,
        "progress": progress,
    }


@router.get("/analysis/{analysis_id}/status")
async def get_analysis_status(analysis_id: int, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Analysis).where(Analysis.id == analysis_id))
    analysis = result.scalar_one_or_none()

    if not analysis:
        raise HTTPException(status_code=404, detail="Analysis not found")

    progress = task_manager.get_progress(f"analysis_{analysis_id}")

    return {
        "analysis_id": analysis.id,
        "company_id": analysis.company_id,
        "mode": analysis.mode,
        "status": analysis.status,
        "progress": progress,
    }
