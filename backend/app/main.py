from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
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
async def index():
    from fastapi.responses import HTMLResponse

    template = templates.get_template("index.html")
    html = template.render(request=None)
    return HTMLResponse(content=html)


@app.get("/health")
async def health():
    return {"status": "ok"}
