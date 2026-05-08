from __future__ import annotations

from datetime import timedelta
from typing import Literal, cast

from fastapi import APIRouter, Depends, Query, Request, Response
from sqlalchemy.ext.asyncio import AsyncSession

from src.api.errors import ApiError
from src.api.schemas.project_create import (
    ProjectCreateEnvelope,
    ProjectCreateRequest,
    ProjectResponse,
)
from src.api.schemas.project_patch import ProjectMetadataPatchRequest, ProjectPatchResponse
from src.api.schemas.project_retire import ProjectRetirementResponse
from src.models.database import get_db_session
from src.persistence.budget_import_repository import BudgetImportRepository
from src.persistence.contracted_budget_repository import ContractedBudgetRepository
from src.persistence.project_association_repository import ProjectAssociationRepository
from src.persistence.project_auxiliary_repository import ProjectAuxiliaryRepository
from src.persistence.project_repository import ProjectRepository
from src.persistence.project_retirement_audit_repository import ProjectRetirementAuditRepository
from src.services.budget_import_validation_service import BudgetImportValidationService
from src.services.project_creation_service import ProjectCreationService
from src.services.project_metadata_service import ProjectMetadataService
from src.services.project_retirement_service import ProjectRetirementService

router = APIRouter(prefix="/projects", tags=["projects"])


@router.post("", status_code=201, response_model=ProjectCreateEnvelope)
async def create_project(
    body: ProjectCreateRequest,
    response: Response,
    request: Request,
    session: AsyncSession = Depends(get_db_session),
) -> ProjectCreateEnvelope:
    project_repo = ProjectRepository(session)
    budget_repo = ContractedBudgetRepository(session)
    import_repo = BudgetImportRepository(session)

    # Fail-fast row validation keeps wizard creation atomic.
    validator = BudgetImportValidationService()
    _, row_errors = validator.validate_rows([r.model_dump() for r in body.importedRows])
    if row_errors:
        raise ApiError(400, "validation_error", "invalid or unmappable CSV rows", row_errors)

    creation_service = ProjectCreationService()
    try:
        project, duplicate_status, routing = await creation_service.create_project(
            body.model_dump(),
            project_repo,
            budget_repo,
            import_repo,
        )
    except ValueError as exc:
        if str(exc) == "csv_validation_failed":
            raise ApiError(400, "validation_error", "invalid or unmappable CSV rows") from exc
        raise

    response.headers["Location"] = f"{request.base_url}projects/{project.id}"
    duplicate_state = cast(Literal["new", "duplicate"], duplicate_status)
    return ProjectCreateEnvelope(
        project=ProjectResponse(
            id=project.id,
            name=project.name,
            studio=project.studio_label,
            createdAt=project.created_at.isoformat(),
            updatedAt=project.updated_at.isoformat(),
            routingDirective=routing,
            duplicateStatus=duplicate_state,
        )
    )


@router.patch("/{project_id}", response_model=ProjectPatchResponse)
async def patch_project_metadata(
    project_id: str,
    body: ProjectMetadataPatchRequest,
    session: AsyncSession = Depends(get_db_session),
) -> ProjectPatchResponse:
    service = ProjectMetadataService()
    repo = ProjectRepository(session)

    try:
        payload = body.model_dump(exclude_none=True)
        project = await service.update_metadata(project_id, payload, repo)
        await repo.commit()
    except ValueError as exc:
        await repo.rollback()
        raise ApiError(400, "validation_error", str(exc)) from exc

    return ProjectPatchResponse(id=project.id, metadata=project.metadata_dict())


@router.delete("/{project_id}", response_model=ProjectRetirementResponse)
async def retire_project(
    project_id: str,
    reason: str = Query(..., min_length=3),
    actorId: str = Query("system"),
    session: AsyncSession = Depends(get_db_session),
) -> ProjectRetirementResponse:
    project_repo = ProjectRepository(session)
    service = ProjectRetirementService()
    audit_repo = ProjectRetirementAuditRepository(session)
    association_repo = ProjectAssociationRepository(session)
    auxiliary_repo = ProjectAuxiliaryRepository(session)

    try:
        project, audit = await service.retire_project(
            project_id,
            actorId,
            reason,
            project_repo,
            audit_repo,
            association_repo,
            auxiliary_repo,
        )
    except ValueError as exc:
        await project_repo.rollback()
        raise ApiError(400, "validation_error", str(exc)) from exc

    scheduled = (project.deleted_at + timedelta(days=30)).isoformat() if project.deleted_at else ""

    return ProjectRetirementResponse(
        id=project.id,
        deletedAt=project.deleted_at.isoformat() if project.deleted_at else "",
        deletedBy=project.deleted_by or "",
        deletionReason=project.deletion_reason or "",
        scheduledPurgeAt=scheduled,
        restoreUrl=f"/projects/{project.id}/restore",
        auditEntryId=audit.id,
    )
