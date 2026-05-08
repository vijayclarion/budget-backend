from __future__ import annotations

from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, Field, field_validator


class ContractedBudgetInput(BaseModel):
    developmentCosts: Decimal = Decimal("0")
    portingCosts: Decimal = Decimal("0")
    externalCosts: Decimal = Decimal("0")
    reserve: Decimal = Decimal("0")
    contingency: Decimal = Decimal("0")
    marketing: Decimal = Decimal("0")


class BudgetImportRowInput(BaseModel):
    sectionId: str
    subsectionId: str
    roleOrItemLabel: str
    departmentOrCategory: str | None = None
    personName: str | None = None
    periodValues: dict[str, float]


class ProjectCreateRequest(BaseModel):
    studioId: str
    name: str = Field(min_length=1, max_length=256)
    template: Literal["blank", "demo", "wizard"]
    studio: str | None = None
    startDate: str | None = None
    monthCount: int | None = Field(default=None, ge=1, le=120)
    multiCurrency: bool = False
    altCurrency: str | None = None
    pointPerson: list[str] = Field(default_factory=list)
    platforms: list[str] = Field(default_factory=list)
    targetReleaseDate: str | None = None
    masterBudget: ContractedBudgetInput | None = None
    importedRows: list[BudgetImportRowInput] = Field(default_factory=list)
    targetMode: Literal["both", "live", "greenlit"] | None = None
    actorId: str = "system"

    @field_validator("startDate", "targetReleaseDate")
    @classmethod
    def validate_month_format(cls, value: str | None) -> str | None:
        if value is None:
            return value
        if len(value) != 7 or value[4] != "-":
            raise ValueError("date values must use YYYY-MM")
        return value


class ProjectResponse(BaseModel):
    id: str
    name: str
    studio: str | None
    createdAt: str
    updatedAt: str
    routingDirective: str
    duplicateStatus: Literal["new", "duplicate"]


class ProjectCreateEnvelope(BaseModel):
    project: ProjectResponse
