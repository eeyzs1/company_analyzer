from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent

app = FastAPI(title="CompanyAnalyzer", version="0.1.0")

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
