from __future__ import annotations

from uuid import uuid4

from sqlalchemy.ext.asyncio import AsyncSession

from src.models.budget_import_row import BudgetImportRow


class BudgetImportRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def insert_many(
        self,
        project_id: str,
        rows: list[dict],
        target_mode: str,
    ) -> list[BudgetImportRow]:
        inserted: list[BudgetImportRow] = []
        for row in rows:
            model = BudgetImportRow(
                id=str(uuid4()),
                project_id=project_id,
                section_id=row["sectionId"],
                subsection_id=row["subsectionId"],
                role_or_item_label=row["roleOrItemLabel"],
                department_or_category=row.get("departmentOrCategory"),
                person_name=row.get("personName"),
                period_values=row.get("periodValues", {}),
                target_mode=target_mode,
            )
            self.session.add(model)
            inserted.append(model)
        await self.session.flush()
        return inserted
