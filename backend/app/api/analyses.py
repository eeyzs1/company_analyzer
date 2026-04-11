from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, update
from typing import List
from pydantic import BaseModel

from app.database import get_db
from app.models.models import Analysis, AnalysisDimension, Company
from app.services.scoring_service import scoring_service
from app.services.task_manager import task_manager

router = APIRouter(prefix="/api/analyses", tags=["analyses"])


class CompareRequest(BaseModel):
    analysis_ids: List[int]


@router.get("/{analysis_id}")
async def get_analysis(analysis_id: int, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Analysis).where(Analysis.id == analysis_id))
    analysis = result.scalar_one_or_none()

    if not analysis:
        raise HTTPException(status_code=404, detail="Analysis not found")

    dims_result = await db.execute(
        select(AnalysisDimension).where(AnalysisDimension.analysis_id == analysis_id)
    )
    dimensions = dims_result.scalars().all()

    dim_list = []
    for d in dimensions:
        dim_list.append({
            "dimension_name": d.dimension_name,
            "score": d.score,
            "risk_level": d.risk_level,
            "summary": d.summary,
            "key_findings": d.key_findings,
            "evidence": d.evidence,
        })

    score_report = scoring_service.generate_score_report(dim_list)

    company_result = await db.execute(select(Company).where(Company.id == analysis.company_id))
    company = company_result.scalar_one_or_none()

    async with db.begin():
        await db.execute(
            update(Analysis)
            .where(Analysis.id == analysis_id)
            .values(
                overall_score=score_report["overall_score"],
                recommendation=score_report["recommendation"]["label"],
            )
        )

    return {
        "id": analysis.id,
        "company_id": analysis.company_id,
        "company_name": company.name if company else None,
        "mode": analysis.mode,
        "status": analysis.status,
        "overall_score": score_report["overall_score"],
        "recommendation": score_report["recommendation"],
        "dimensions": score_report["scored_dimensions"],
        "created_at": analysis.created_at.isoformat() if analysis.created_at else None,
    }


@router.get("/")
async def list_analyses(
    skip: int = 0,
    limit: int = 20,
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(Analysis).offset(skip).limit(limit).order_by(Analysis.created_at.desc())
    )
    analyses = result.scalars().all()

    items = []
    for a in analyses:
        company_result = await db.execute(select(Company).where(Company.id == a.company_id))
        company = company_result.scalar_one_or_none()
        items.append({
            "id": a.id,
            "company_name": company.name if company else None,
            "mode": a.mode,
            "status": a.status,
            "overall_score": a.overall_score,
            "recommendation": a.recommendation,
            "created_at": a.created_at.isoformat() if a.created_at else None,
        })

    return {"items": items, "total": len(items)}


@router.delete("/{analysis_id}")
async def delete_analysis(analysis_id: int, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Analysis).where(Analysis.id == analysis_id))
    analysis = result.scalar_one_or_none()

    if not analysis:
        raise HTTPException(status_code=404, detail="Analysis not found")

    await db.delete(analysis)
    await db.commit()

    return {"message": "Analysis deleted"}


@router.get("/{analysis_id}/status")
async def get_analysis_status(analysis_id: int, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Analysis).where(Analysis.id == analysis_id))
    analysis = result.scalar_one_or_none()

    if not analysis:
        raise HTTPException(status_code=404, detail="Analysis not found")

    progress = task_manager.get_progress(f"analysis_{analysis_id}")

    return {
        "analysis_id": analysis.id,
        "status": analysis.status,
        "progress": progress,
    }


@router.post("/compare")
async def compare_analyses(req: CompareRequest, db: AsyncSession = Depends(get_db)):
    if len(req.analysis_ids) < 2 or len(req.analysis_ids) > 4:
        raise HTTPException(
            status_code=400,
            detail="Must compare 2-4 analyses",
        )

    comparisons = []
    for aid in req.analysis_ids:
        result = await db.execute(select(Analysis).where(Analysis.id == aid))
        analysis = result.scalar_one_or_none()

        if not analysis:
            raise HTTPException(status_code=404, detail=f"Analysis {aid} not found")

        dims_result = await db.execute(
            select(AnalysisDimension).where(AnalysisDimension.analysis_id == aid)
        )
        dimensions = dims_result.scalars().all()

        company_result = await db.execute(select(Company).where(Company.id == analysis.company_id))
        company = company_result.scalar_one_or_none()

        dim_list = []
        for d in dimensions:
            dim_list.append({
                "dimension_name": d.dimension_name,
                "score": d.score,
                "risk_level": d.risk_level,
                "summary": d.summary,
                "key_findings": d.key_findings,
                "evidence": d.evidence,
            })

        score_report = scoring_service.generate_score_report(dim_list)

        comparisons.append({
            "analysis_id": aid,
            "company_name": company.name if company else None,
            "overall_score": score_report["overall_score"],
            "recommendation": score_report["recommendation"],
            "dimension_scores": score_report["dimension_scores"],
            "scored_dimensions": score_report["scored_dimensions"],
        })

    return {"comparisons": comparisons}


@router.post("/{analysis_id}/upgrade")
async def upgrade_analysis(
    analysis_id: int,
    background_tasks: BackgroundTasks,
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(select(Analysis).where(Analysis.id == analysis_id))
    analysis = result.scalar_one_or_none()

    if not analysis:
        raise HTTPException(status_code=404, detail="Analysis not found")

    if analysis.mode == "deep":
        raise HTTPException(status_code=400, detail="Analysis is already deep mode")

    new_analysis = Analysis(
        company_id=analysis.company_id,
        mode="deep",
        status="pending",
    )
    db.add(new_analysis)
    await db.commit()
    await db.refresh(new_analysis)

    async def run_deep():
        await task_manager.start_analysis(new_analysis.company_id, "deep")

    background_tasks.add_task(run_deep)

    return {
        "new_analysis_id": new_analysis.id,
        "mode": "deep",
        "status": "pending",
    }
