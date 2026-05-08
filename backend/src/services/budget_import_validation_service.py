from __future__ import annotations

import re


class BudgetImportValidationService:
    MONTH_PATTERN = re.compile(r"^\d{4}-\d{2}$")

    def validate_rows(self, rows: list[dict]) -> tuple[list[dict], list[dict]]:
        errors: list[dict] = []
        valid_rows: list[dict] = []

        for index, row in enumerate(rows):
            row_errors: list[str] = []
            if not row.get("sectionId"):
                row_errors.append("sectionId is required")
            if not row.get("subsectionId"):
                row_errors.append("subsectionId is required")
            if not row.get("roleOrItemLabel"):
                row_errors.append("roleOrItemLabel is required")

            period_values = row.get("periodValues", {})
            if not period_values:
                row_errors.append("periodValues must contain at least one month")
            else:
                for period in period_values.keys():
                    if not self.MONTH_PATTERN.match(period):
                        row_errors.append(f"invalid month key: {period}")

            if row_errors:
                errors.append({"row": index, "messages": row_errors})
            else:
                valid_rows.append(row)

        return valid_rows, errors
