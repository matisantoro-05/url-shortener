from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI, HTTPException, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy.orm import Session
from starlette.templating import Jinja2Templates

from app.constants import RESERVED_ALIASES
from app.database import Base, apply_sqlite_migrations, engine, get_db
from app.schemas import LinkStatsResponse, ShortenRequest, ShortenResponse
from app.services import create_short_link, get_link_by_alias, increment_clicks, link_expired


@asynccontextmanager
async def lifespan(_app: FastAPI):
    Base.metadata.create_all(bind=engine)
    apply_sqlite_migrations()
    yield


app = FastAPI(title="Acortador de URLs", lifespan=lifespan)

templates = Jinja2Templates(directory="app/templates")
app.mount("/static", StaticFiles(directory="app/static"), name="static")


@app.get("/", response_class=HTMLResponse)
def landing(request: Request) -> HTMLResponse:
    # Starlette 1.0+: (request, name, context?). `request` se inyecta solo en el contexto.
    return templates.TemplateResponse(request, "index.html")


@app.post("/api/shorten", response_model=ShortenResponse)
def api_shorten(payload: ShortenRequest, request: Request, db: Session = Depends(get_db)) -> ShortenResponse:
    link = create_short_link(
        db,
        str(payload.url),
        custom_alias=payload.custom_alias,
        expires_in_hours=payload.expires_in_hours,
    )

    base = str(request.base_url).rstrip("/")
    short_url = f"{base}/{link.alias}"

    return ShortenResponse(
        alias=link.alias,
        short_url=short_url,
        original_url=link.original_url,
        click_count=int(link.click_count or 0),
        expires_at=link.expires_at,
    )


@app.get("/api/stats/{alias}", response_model=LinkStatsResponse)
def api_link_stats(alias: str, db: Session = Depends(get_db)) -> LinkStatsResponse:
    if alias in RESERVED_ALIASES:
        raise HTTPException(status_code=404, detail="No encontrado")

    link = get_link_by_alias(db, alias)
    if not link:
        raise HTTPException(status_code=404, detail="Alias no encontrado")

    expired = link_expired(link)
    return LinkStatsResponse(
        alias=link.alias,
        click_count=int(link.click_count or 0),
        expires_at=link.expires_at,
        expired=expired,
    )


@app.get("/{alias}")
def redirect_by_alias(alias: str, db: Session = Depends(get_db)) -> RedirectResponse:
    if alias in RESERVED_ALIASES:
        raise HTTPException(status_code=404, detail="No encontrado")

    link = get_link_by_alias(db, alias)
    if not link:
        raise HTTPException(status_code=404, detail="Alias no encontrado")

    if link_expired(link):
        raise HTTPException(status_code=410, detail="Enlace expirado")

    increment_clicks(db, link.id)
    return RedirectResponse(url=link.original_url, status_code=302)
