from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks
from fastapi.responses import HTMLResponse
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, update
from typing import List
from pydantic import BaseModel
import uuid as uuid_lib

from app.database import get_db
from app.models.models import Analysis, AnalysisDimension, Company, ShareLink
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


@router.post("/{analysis_id}/share")
async def create_share_link(analysis_id: int, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Analysis).where(Analysis.id == analysis_id))
    analysis = result.scalar_one_or_none()

    if not analysis:
        raise HTTPException(status_code=404, detail="Analysis not found")

    share_uuid = str(uuid_lib.uuid4())
    share_link = ShareLink(uuid=share_uuid, analysis_id=analysis_id)
    db.add(share_link)
    await db.commit()

    return {"share_url": f"/share/{share_uuid}", "uuid": share_uuid}


@router.get("/share/{share_uuid}")
async def get_shared_analysis(share_uuid: str, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(ShareLink).where(ShareLink.uuid == share_uuid))
    share = result.scalar_one_or_none()

    if not share:
        raise HTTPException(status_code=404, detail="Share link not found")

    return await get_analysis(share.analysis_id, db)


@router.get("/{analysis_id}/pdf")
async def export_pdf(analysis_id: int, db: AsyncSession = Depends(get_db)):
    analysis_data = await get_analysis(analysis_id, db)

    html_content = f"""<!DOCTYPE html>
<html>
<head>
<meta charset="UTF-8">
<style>
    body {{ font-family: "Microsoft YaHei", sans-serif; padding: 40px; color: #333; }}
    h1 {{ color: #4f46e5; border-bottom: 2px solid #4f46e5; padding-bottom: 10px; }}
    .score {{ font-size: 48px; font-weight: bold; color: #4f46e5; text-align: center; margin: 20px 0; }}
    .recommendation {{ text-align: center; font-size: 18px; margin-bottom: 30px; }}
    .dimension {{ margin-bottom: 20px; padding: 15px; border: 1px solid #e5e7eb; border-radius: 8px; }}
    .dimension h3 {{ margin: 0 0 8px 0; color: #1f2937; }}
    .dimension .score {{ font-size: 24px; text-align: right; }}
    .risk-red {{ border-left: 4px solid #ef4444; }}
    .risk-yellow {{ border-left: 4px solid #eab308; }}
    .risk-green {{ border-left: 4px solid #22c55e; }}
</style>
</head>
<body>
    <h1>{analysis_data.get('company_name', '公司分析报告')}</h1>
    <div class="score">{analysis_data.get('overall_score', 0)}</div>
    <div class="recommendation">{analysis_data.get('recommendation', {}).get('label', '-')}</div>
    <p>{analysis_data.get('recommendation', {}).get('reasoning', '')}</p>
"""

    for dim in analysis_data.get('dimensions', []):
        risk_class = f"risk-{dim.get('risk_indicator', 'yellow')}"
        html_content += f"""
    <div class="dimension {risk_class}">
        <h3>{dim.get('dimension_name', '')} - {dim.get('score', '-')}</h3>
        <p>{dim.get('summary', '')}</p>
        <ul>
"""
        for finding in dim.get('key_findings', []):
            html_content += f"            <li>{finding}</li>\n"
        html_content += "        </ul>\n    </div>\n"

    html_content += "</body></html>"

    try:
        from weasyprint import HTML
        pdf_bytes = HTML(string=html_content).write_pdf()
        return HTMLResponse(
            content=pdf_bytes,
            media_type="application/pdf",
            headers={"Content-Disposition": f"attachment; filename=analysis_{analysis_id}.pdf"},
        )
    except Exception:
        return HTMLResponse(content=html_content)
