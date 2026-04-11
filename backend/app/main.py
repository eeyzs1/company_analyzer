from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from fastapi.responses import HTMLResponse
from pathlib import Path

from app.database import init_db
from app.api.tasks import router as tasks_router
from app.api.auth import router as auth_router
from app.api.companies import router as companies_router
from app.api.analyses import router as analyses_router

BASE_DIR = Path(__file__).resolve().parent


@asynccontextmanager
async def lifespan(app: FastAPI):
    await init_db()
    yield


app = FastAPI(title="CompanyAnalyzer", version="0.1.0", lifespan=lifespan)

app.include_router(tasks_router)
app.include_router(auth_router)
app.include_router(companies_router)
app.include_router(analyses_router)

app.mount("/static", StaticFiles(directory=str(BASE_DIR / "static")), name="static")

templates = Jinja2Templates(directory=str(BASE_DIR / "templates"))


@app.get("/")
async def index(request: Request):
    return templates.TemplateResponse("index.html", {"request": request})


@app.get("/analyses/{analysis_id}/progress")
async def progress_page(request: Request, analysis_id: int):
    return templates.TemplateResponse("progress.html", {"request": request, "analysis_id": analysis_id})


@app.get("/analyses/{analysis_id}/report")
async def report_page(request: Request, analysis_id: int):
    return templates.TemplateResponse("report.html", {"request": request, "analysis_id": analysis_id})


@app.get("/login")
async def login_page(request: Request):
    return templates.TemplateResponse("login.html", {"request": request})


@app.get("/register")
async def register_page(request: Request):
    return templates.TemplateResponse("register.html", {"request": request})


@app.get("/history")
async def history_page(request: Request):
    return templates.TemplateResponse("history.html", {"request": request})


@app.get("/compare")
async def compare_page(request: Request):
    return templates.TemplateResponse("compare.html", {"request": request})


@app.get("/planner")
async def planner_page(request: Request):
    return templates.TemplateResponse("planner_dashboard.html", {"request": request})


@app.get("/share/{share_uuid}")
async def share_report_page(request: Request, share_uuid: str):
    return templates.TemplateResponse("share_report.html", {"request": request, "share_uuid": share_uuid})


@app.get("/health")
async def health():
    return {"status": "ok"}
