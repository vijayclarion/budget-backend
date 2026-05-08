from __future__ import annotations

from decimal import Decimal

from sqlalchemy.ext.asyncio import AsyncSession

from src.models.contracted_budget import ContractedBudgetSummary


class ContractedBudgetRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def upsert(self, project_id: str, values: dict | None) -> ContractedBudgetSummary:
        values = values or {}
        model = ContractedBudgetSummary(
            project_id=project_id,
            development_costs=Decimal(str(values.get("developmentCosts", 0))),
            porting_costs=Decimal(str(values.get("portingCosts", 0))),
            external_costs=Decimal(str(values.get("externalCosts", 0))),
            reserve=Decimal(str(values.get("reserve", 0))),
            contingency=Decimal(str(values.get("contingency", 0))),
            marketing=Decimal(str(values.get("marketing", 0))),
        )
        self.session.add(model)
        await self.session.flush()
        return model
