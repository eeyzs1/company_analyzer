from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.database import get_db
from app.models.models import Company, Analysis
from app.schemas.schemas import CompanySearchRequest, CompanyResponse
from app.services.task_manager import task_manager

router = APIRouter(prefix="/api/companies", tags=["companies"])


@router.post("/search")
async def search_company(
    req: CompanySearchRequest,
    background_tasks: BackgroundTasks,
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(select(Company).where(Company.name == req.company_name))
    company = result.scalar_one_or_none()

    if not company:
        company = Company(name=req.company_name)
        db.add(company)
        await db.commit()
        await db.refresh(company)

    analysis = Analysis(
        company_id=company.id,
        mode=req.mode,
        status="pending",
    )
    db.add(analysis)
    await db.commit()
    await db.refresh(analysis)

    async def run_pipeline():
        task_ids = await task_manager.start_crawl(company.id, company.name)
        await task_manager.start_analysis(company.id, req.mode, analysis_id=analysis.id)

    background_tasks.add_task(run_pipeline)

    return {
        "company_id": company.id,
        "analysis_id": analysis.id,
        "mode": req.mode,
        "status": "pending",
    }


@router.get("/{company_id}", response_model=CompanyResponse)
async def get_company(company_id: int, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Company).where(Company.id == company_id))
    company = result.scalar_one_or_none()

    if not company:
        raise HTTPException(status_code=404, detail="Company not found")

    return CompanyResponse(
        id=company.id,
        name=company.name,
        industry=company.industry,
        founded_date=company.founded_date,
        scale=company.scale,
        operating_status=company.operating_status,
    )
