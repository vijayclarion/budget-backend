from __future__ import annotations

from datetime import datetime
from typing import Any

from sqlalchemy import JSON, Boolean, DateTime, String
from sqlalchemy.orm import Mapped, mapped_column

from .database import Base


class Project(Base):
    __tablename__ = "projects"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    studio_id: Mapped[str] = mapped_column(String(64), nullable=False)
    name: Mapped[str] = mapped_column(String(256), nullable=False)
    studio_label: Mapped[str | None] = mapped_column(String(256), nullable=True)
    icon: Mapped[str | None] = mapped_column(String(128), nullable=True)
    start_month: Mapped[str | None] = mapped_column(String(7), nullable=True)
    month_count: Mapped[int | None] = mapped_column(nullable=True)
    target_release_date: Mapped[str | None] = mapped_column(String(7), nullable=True)
    platforms: Mapped[list[str]] = mapped_column(JSON, default=list)
    point_people: Mapped[list[str]] = mapped_column(JSON, default=list)
    multi_currency: Mapped[bool] = mapped_column(Boolean, default=False)
    alt_currency: Mapped[str | None] = mapped_column(String(8), nullable=True)
    creation_path: Mapped[str] = mapped_column(String(16), nullable=False)
    status: Mapped[str] = mapped_column(String(16), default="active")

    deleted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    deleted_by: Mapped[str | None] = mapped_column(String(64), nullable=True)
    deletion_reason: Mapped[str | None] = mapped_column(String(512), nullable=True)
    purge_eligible_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    created_by: Mapped[str] = mapped_column(String(64), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    updated_by: Mapped[str] = mapped_column(String(64), nullable=False)

    def metadata_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "name": self.name,
            "studio": self.studio_label,
            "icon": self.icon,
            "targetReleaseDate": self.target_release_date,
            "platforms": self.platforms,
            "pointPerson": self.point_people,
            "multiCurrency": self.multi_currency,
            "altCurrency": self.alt_currency,
            "updatedAt": self.updated_at,
            "updatedBy": self.updated_by,
        }
