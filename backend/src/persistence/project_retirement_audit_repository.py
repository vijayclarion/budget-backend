from __future__ import annotations

from datetime import datetime, timezone
from uuid import uuid4

from sqlalchemy.ext.asyncio import AsyncSession

from src.models.project_retirement_audit import ProjectRetirementAudit


class ProjectRetirementAuditRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def create(
        self,
        project_id: str,
        actor_id: str,
        reason: str,
        snapshot_ref: str,
    ) -> ProjectRetirementAudit:
        audit = ProjectRetirementAudit(
            id=str(uuid4()),
            project_id=project_id,
            action="retire",
            actor_id=actor_id,
            reason=reason,
            snapshot_ref=snapshot_ref,
            created_at=datetime.now(timezone.utc),
        )
        self.session.add(audit)
        await self.session.flush()
        return audit
