from pathlib import Path

from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates

router = APIRouter(tags=["demo"])

BASE_DIR = Path(__file__).resolve().parent.parent
templates = Jinja2Templates(directory=str(BASE_DIR / "templates"))


@router.get("/", include_in_schema=False)
def root_redirect():
    return RedirectResponse(url="/demo")


@router.get("/demo", response_class=HTMLResponse, include_in_schema=False)
def demo_page(request: Request):
    return templates.TemplateResponse(
        request=request,
        name="demo.html",
    )