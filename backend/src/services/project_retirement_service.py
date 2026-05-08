from __future__ import annotations

from src.persistence.project_association_repository import ProjectAssociationRepository
from src.persistence.project_auxiliary_repository import ProjectAuxiliaryRepository
from src.persistence.project_repository import ProjectRepository
from src.persistence.project_retirement_audit_repository import ProjectRetirementAuditRepository


class ProjectRetirementService:
    async def retire_project(
        self,
        project_id: str,
        actor_id: str,
        reason: str,
        project_repo: ProjectRepository,
        audit_repo: ProjectRetirementAuditRepository,
        association_repo: ProjectAssociationRepository,
        auxiliary_repo: ProjectAuxiliaryRepository,
    ):
        project = await project_repo.retire(project_id, actor_id, reason)
        snapshot_ref = f"snapshot://project/{project.id}/{project.updated_at.isoformat()}"
        audit = await audit_repo.create(project.id, actor_id, reason, snapshot_ref)
        await association_repo.remove_active_associations(project.id)
        await auxiliary_repo.retire_auxiliary_data(project.id)
        await project_repo.commit()
        return project, audit
