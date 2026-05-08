from __future__ import annotations


class ProtectedFieldGuardService:
    PROTECTED_PREFIXES = (
        "rows",
        "ledger",
        "phases",
        "phaseAssignment",
        "masterBudget",
        "greenlit",
    )

    def validate(self, payload: dict) -> None:
        blocked = [k for k in payload.keys() if k.startswith(self.PROTECTED_PREFIXES)]
        if blocked:
            fields = ", ".join(sorted(blocked))
            raise ValueError(f"protected fields are not allowed in metadata update: {fields}")
