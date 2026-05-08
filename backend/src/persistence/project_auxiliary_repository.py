from __future__ import annotations

from sqlalchemy.ext.asyncio import AsyncSession


class ProjectAuxiliaryRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def retire_auxiliary_data(self, project_id: str) -> None:
        _ = project_id
        # Placeholder for related auxiliary data retirement.
        await self.session.flush()
