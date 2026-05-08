from __future__ import annotations

from decimal import Decimal

from sqlalchemy import ForeignKey, Numeric, String
from sqlalchemy.orm import Mapped, mapped_column

from .database import Base


class ContractedBudgetSummary(Base):
    __tablename__ = "contracted_budget_summaries"

    project_id: Mapped[str] = mapped_column(String(64), ForeignKey("projects.id"), primary_key=True)
    development_costs: Mapped[Decimal] = mapped_column(Numeric(14, 2), default=Decimal("0"))
    porting_costs: Mapped[Decimal] = mapped_column(Numeric(14, 2), default=Decimal("0"))
    external_costs: Mapped[Decimal] = mapped_column(Numeric(14, 2), default=Decimal("0"))
    reserve: Mapped[Decimal] = mapped_column(Numeric(14, 2), default=Decimal("0"))
    contingency: Mapped[Decimal] = mapped_column(Numeric(14, 2), default=Decimal("0"))
    marketing: Mapped[Decimal] = mapped_column(Numeric(14, 2), default=Decimal("0"))

    @property
    def total_project_costs(self) -> Decimal:
        return (
            self.development_costs
            + self.porting_costs
            + self.external_costs
            + self.reserve
            + self.contingency
            + self.marketing
        )
