from __future__ import annotations

from pydantic import BaseModel


class ProjectRetirementResponse(BaseModel):
    id: str
    deletedAt: str
    deletedBy: str
    deletionReason: str
    scheduledPurgeAt: str
    restoreUrl: str
    auditEntryId: str
