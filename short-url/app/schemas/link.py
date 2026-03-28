from datetime import datetime

from pydantic import BaseModel, Field, HttpUrl, field_validator


class ShortenRequest(BaseModel):
    url: HttpUrl = Field(..., description="URL larga a acortar")
    custom_alias: str | None = Field(
        default=None,
        description="Alias personalizado (opcional). Letras y numeros, entre 3 y 16 caracteres.",
    )
    expires_in_hours: int | None = Field(
        default=None,
        description="Enlace temporal: horas hasta que expire (1–8760).",
        ge=1,
        le=8760,
    )

    @field_validator("custom_alias", mode="before")
    @classmethod
    def empty_custom_alias_to_none(cls, v: object) -> object:
        if isinstance(v, str) and not v.strip():
            return None
        return v


class ShortenResponse(BaseModel):
    alias: str
    short_url: str
    original_url: str
    click_count: int
    expires_at: datetime | None = None


class LinkStatsResponse(BaseModel):
    alias: str
    click_count: int
    expires_at: datetime | None = None
    expired: bool
