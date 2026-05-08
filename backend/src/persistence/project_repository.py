from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import cast

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.models.project import Project


class ProjectRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def create(self, project: Project) -> Project:
        self.session.add(project)
        await self.session.flush()
        return project

    async def get_by_id(self, project_id: str) -> Project | None:
        stmt = select(Project).where(Project.id == project_id)
        return cast(Project | None, await self.session.scalar(stmt))

    async def find_duplicate(self, fingerprint: str, window_start: datetime) -> Project | None:
        stmt = (
            select(Project)
            .where(Project.status == "active")
            .where(Project.created_at >= window_start)
            .where(Project.icon == fingerprint)
            .order_by(Project.created_at.desc())
            .limit(1)
        )
        return cast(Project | None, await self.session.scalar(stmt))

    async def metadata_update(self, project_id: str, metadata: dict, actor_id: str) -> Project:
        project = await self.get_by_id(project_id)
        if project is None or project.status != "active":
            raise ValueError("project not found")

        mapping = {
            "name": "name",
            "studio": "studio_label",
            "icon": "icon",
            "targetReleaseDate": "target_release_date",
            "platforms": "platforms",
            "pointPerson": "point_people",
            "multiCurrency": "multi_currency",
            "altCurrency": "alt_currency",
        }

        for k, v in metadata.items():
            attr = mapping.get(k)
            if attr is not None and v is not None:
                setattr(project, attr, v)

        project.updated_at = datetime.now(timezone.utc)
        project.updated_by = actor_id
        await self.session.flush()
        return project

    async def retire(self, project_id: str, actor_id: str, reason: str) -> Project:
        project = await self.get_by_id(project_id)
        if project is None or project.status != "active":
            raise ValueError("project not found")

        now = datetime.now(timezone.utc)
        project.status = "deleted"
        project.deleted_at = now
        project.deleted_by = actor_id
        project.deletion_reason = reason
        project.purge_eligible_at = now.replace(microsecond=0) + timedelta(days=30)
        project.updated_at = now
        project.updated_by = actor_id
        await self.session.flush()
        return project

    async def commit(self) -> None:
        await self.session.commit()

    async def rollback(self) -> None:
        await self.session.rollback()
