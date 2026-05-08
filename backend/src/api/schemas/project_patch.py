from __future__ import annotations

from pydantic import BaseModel, ConfigDict, field_validator


class ProjectMetadataPatchRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str | None = None
    studio: str | None = None
    icon: str | None = None
    targetReleaseDate: str | None = None
    platforms: list[str] | None = None
    pointPerson: list[str] | None = None
    multiCurrency: bool | None = None
    altCurrency: str | None = None
    actorId: str = "system"

    @field_validator("targetReleaseDate")
    @classmethod
    def validate_month_format(cls, value: str | None) -> str | None:
        if value is None:
            return value
        if len(value) != 7 or value[4] != "-":
            raise ValueError("targetReleaseDate must use YYYY-MM")
        return value


class ProjectPatchResponse(BaseModel):
    id: str
    metadata: dict
