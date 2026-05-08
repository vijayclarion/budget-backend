from __future__ import annotations

import logging
import os
from datetime import datetime, timezone
from uuid import uuid4

from src.models.project import Project
from src.persistence.budget_import_repository import BudgetImportRepository
from src.persistence.contracted_budget_repository import ContractedBudgetRepository
from src.persistence.project_repository import ProjectRepository
from src.services.budget_import_validation_service import BudgetImportValidationService
from src.services.duplicate_detection_service import DuplicateDetectionService

logger = logging.getLogger("services.project_creation")


class ProjectCreationService:
    def __init__(self) -> None:
        self.csv_validator = BudgetImportValidationService()
        self.duplicate_detector = DuplicateDetectionService(
            window_seconds=int(os.getenv("DUPLICATE_WINDOW_SECONDS", "60"))
        )

    async def create_project(
        self,
        payload: dict,
        project_repo: ProjectRepository,
        budget_repo: ContractedBudgetRepository,
        import_repo: BudgetImportRepository,
    ) -> tuple[Project, str, str]:
        fingerprint = self.duplicate_detector.build_fingerprint(payload)
        duplicate = await self.duplicate_detector.find_duplicate(project_repo, fingerprint)
        if duplicate is not None:
            routing = self.select_routing_directive(payload)
            logger.info(
                "creation_decision category=duplicate "
                "reason_code=FINGERPRINT_WITHIN_WINDOW project_id=%s routing=%s",
                duplicate.id,
                routing,
            )
            return duplicate, "duplicate", routing

        imported_rows = payload.get("importedRows", [])
        valid_rows, row_errors = self.csv_validator.validate_rows(imported_rows)
        if row_errors:
            raise ValueError("csv_validation_failed")

        now = datetime.now(timezone.utc)
        project = Project(
            id=str(uuid4()),
            studio_id=payload["studioId"],
            name=payload["name"],
            studio_label=payload.get("studio"),
            icon=fingerprint,
            start_month=payload.get("startDate"),
            month_count=payload.get("monthCount"),
            target_release_date=payload.get("targetReleaseDate"),
            platforms=payload.get("platforms", []),
            point_people=payload.get("pointPerson", []),
            multi_currency=payload.get("multiCurrency", False),
            alt_currency=payload.get("altCurrency"),
            creation_path=payload["template"],
            status="active",
            created_at=now,
            created_by=payload.get("actorId", "system"),
            updated_at=now,
            updated_by=payload.get("actorId", "system"),
        )

        await project_repo.create(project)
        await budget_repo.upsert(project.id, payload.get("masterBudget"))

        target_mode = payload.get("targetMode") or "live"
        if valid_rows:
            await import_repo.insert_many(project.id, valid_rows, target_mode)

        await project_repo.commit()
        routing = self.select_routing_directive(payload)
        logger.info(
            "creation_decision category=new "
            "reason_code=NO_DUPLICATE_MATCH project_id=%s routing=%s",
            project.id,
            routing,
        )
        return project, "new", routing

    def select_routing_directive(self, payload: dict) -> str:
        template = payload.get("template")
        has_import = bool(payload.get("importedRows"))
        has_budget = bool(payload.get("masterBudget"))

        if template == "blank":
            return "workspace.setup"
        if template == "demo":
            return "workspace.overview"
        if has_import:
            return "workspace.import-review"
        if has_budget:
            return "workspace.budget-model"
        return "workspace.setup"
