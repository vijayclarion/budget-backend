from __future__ import annotations

import hashlib
import json
from datetime import datetime, timedelta, timezone

from src.persistence.project_repository import ProjectRepository


class DuplicateDetectionService:
    def __init__(self, window_seconds: int = 60):
        self.window_seconds = window_seconds

    def build_fingerprint(self, request_payload: dict) -> str:
        payload = {
            "studioId": request_payload.get("studioId"),
            "name": request_payload.get("name"),
            "template": request_payload.get("template"),
            "startDate": request_payload.get("startDate"),
            "monthCount": request_payload.get("monthCount"),
            "platforms": request_payload.get("platforms", []),
            "pointPerson": request_payload.get("pointPerson", []),
            "masterBudget": request_payload.get("masterBudget") or {},
            "targetMode": request_payload.get("targetMode"),
            "importedRows": request_payload.get("importedRows", []),
        }
        canonical = json.dumps(payload, sort_keys=True, separators=(",", ":"))
        return hashlib.sha256(canonical.encode("utf-8")).hexdigest()

    async def find_duplicate(self, repo: ProjectRepository, fingerprint: str):
        window_start = datetime.now(timezone.utc) - timedelta(seconds=self.window_seconds)
        return await repo.find_duplicate(fingerprint=fingerprint, window_start=window_start)
