from __future__ import annotations

from src.persistence.project_repository import ProjectRepository
from src.services.protected_field_guard_service import ProtectedFieldGuardService


class ProjectMetadataService:
    def __init__(self) -> None:
        self.guard = ProtectedFieldGuardService()

    async def update_metadata(
        self,
        project_id: str,
        payload: dict,
        project_repo: ProjectRepository,
    ):
        self.guard.validate(payload)
        actor_id = payload.get("actorId", "system")
        return await project_repo.metadata_update(project_id, payload, actor_id)
