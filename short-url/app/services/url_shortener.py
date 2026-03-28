import re
import secrets
import string
from datetime import datetime, timedelta, timezone
from urllib.parse import urlparse

from fastapi import HTTPException
from sqlalchemy import func, select, update
from sqlalchemy.orm import Session

from app.constants import RESERVED_ALIASES
from app.models import Link

ALPHANUM = string.ascii_letters + string.digits
ALIAS_LENGTH = 6
MAX_ALIAS_ATTEMPTS = 50
CUSTOM_ALIAS_PATTERN = re.compile(r"^[A-Za-z0-9]{3,16}$")


def _random_alias(length: int = ALIAS_LENGTH) -> str:
    return "".join(secrets.choice(ALPHANUM) for _ in range(length))


def _ensure_http_scheme(url: str) -> str:
    """
    Normaliza URLs tipo 'example.com' a 'https://example.com' para que sean navegables.
    """
    parsed = urlparse(url)
    if not parsed.scheme:
        return f"https://{url}"
    return url


def normalize_original_url(url: str) -> str:
    normalized = _ensure_http_scheme(url.strip())
    parsed = urlparse(normalized)
    if parsed.scheme not in ("http", "https"):
        raise HTTPException(status_code=400, detail="Solo se permiten URLs http/https.")
    if not parsed.netloc:
        raise HTTPException(status_code=400, detail="URL invalida: falta el dominio.")
    return normalized


def _normalize_expires_at(expires_at: datetime | None) -> datetime | None:
    if expires_at is None:
        return None
    if expires_at.tzinfo is None:
        return expires_at.replace(tzinfo=timezone.utc)
    return expires_at


def link_expired(link: Link, *, now: datetime | None = None) -> bool:
    if link.expires_at is None:
        return False
    n = now or datetime.now(timezone.utc)
    exp = _normalize_expires_at(link.expires_at)
    return n > exp


def validate_custom_alias(alias: str) -> str:
    cleaned = alias.strip()
    if not CUSTOM_ALIAS_PATTERN.fullmatch(cleaned):
        raise HTTPException(
            status_code=400,
            detail="Alias invalido: usa 3-16 caracteres alfanumericos (A-Z, a-z, 0-9).",
        )
    if cleaned in RESERVED_ALIASES:
        raise HTTPException(status_code=400, detail="Ese alias esta reservado.")
    return cleaned


def create_short_link(
    db: Session,
    original_url: str,
    *,
    custom_alias: str | None = None,
    expires_in_hours: int | None = None,
) -> Link:
    normalized = normalize_original_url(original_url)

    expires_at: datetime | None = None
    if expires_in_hours is not None:
        expires_at = datetime.now(timezone.utc) + timedelta(hours=int(expires_in_hours))

    if custom_alias is not None:
        alias = validate_custom_alias(custom_alias)
        exists = db.scalar(select(Link).where(Link.alias == alias))
        if exists:
            raise HTTPException(status_code=409, detail="Ese alias ya esta en uso.")

        link = Link(alias=alias, original_url=normalized, click_count=0, expires_at=expires_at)
        db.add(link)
        db.commit()
        db.refresh(link)
        return link

    for _ in range(MAX_ALIAS_ATTEMPTS):
        alias = _random_alias()
        exists = db.scalar(select(Link).where(Link.alias == alias))
        if exists:
            continue

        link = Link(alias=alias, original_url=normalized, click_count=0, expires_at=expires_at)
        db.add(link)
        db.commit()
        db.refresh(link)
        return link

    raise HTTPException(status_code=500, detail="No se pudo generar un alias unico. Intenta de nuevo.")


def get_link_by_alias(db: Session, alias: str) -> Link | None:
    return db.scalar(select(Link).where(Link.alias == alias))


def increment_clicks(db: Session, link_id: int) -> int:
    db.execute(
        update(Link)
        .where(Link.id == link_id)
        .values(click_count=func.coalesce(Link.click_count, 0) + 1)
    )
    db.commit()
    count = db.scalar(select(Link.click_count).where(Link.id == link_id))
    return int(count or 0)
