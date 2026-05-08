from __future__ import annotations

from sqlalchemy.ext.asyncio import AsyncSession


class ProjectAssociationRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def remove_active_associations(self, project_id: str) -> None:
        _ = project_id
        # Placeholder for user-project association cleanup integration.
        await self.session.flush()
