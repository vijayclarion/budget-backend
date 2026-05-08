from __future__ import annotations

from sqlalchemy import JSON, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column

from .database import Base


class BudgetImportRow(Base):
    __tablename__ = "budget_import_rows"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    project_id: Mapped[str] = mapped_column(String(64), ForeignKey("projects.id"), nullable=False)
    section_id: Mapped[str] = mapped_column(String(128), nullable=False)
    subsection_id: Mapped[str] = mapped_column(String(128), nullable=False)
    role_or_item_label: Mapped[str] = mapped_column(String(256), nullable=False)
    department_or_category: Mapped[str | None] = mapped_column(String(128), nullable=True)
    person_name: Mapped[str | None] = mapped_column(String(128), nullable=True)
    period_values: Mapped[dict[str, float]] = mapped_column(JSON, default=dict)
    target_mode: Mapped[str] = mapped_column(String(16), nullable=False)
