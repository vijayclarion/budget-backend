# Quickstart: Project Lifecycle Management

## Purpose
Validate the project lifecycle feature scope manually against the specification and
contracts, without unit or integration test suites.

## Preconditions
- Active branch is `003-refine-fr-015-016`.
- PostgreSQL is available and schema migrations are applied.
- API service runs with FastAPI configuration and logs structured request events.

## 1. Create project (blank)
1. Send POST `/projects` with `template=blank` and minimal required fields.
2. Confirm response status is 201 and `Location` header references created project.
3. Confirm response contains project identifiers and timestamps.

## 2. Create project (wizard + valid CSV)
1. Send POST `/projects` with wizard payload including valid imported rows.
2. Confirm response status is 201.
3. Confirm response includes `routingDirective` aligned to wizard input conditions.
4. Confirm timeline fields reflect imported range behavior.

## 3. Create project (wizard + invalid CSV)
1. Send POST `/projects` with at least one invalid or unmappable imported row.
2. Confirm response is a validation failure (400) with row-level error details.
3. Confirm no project is created.

## 4. Duplicate submission behavior
1. Re-submit the same project creation payload quickly.
2. Confirm best-effort duplicate detection prevents duplicate project records.
3. Confirm duplicate responses return consistent `duplicateStatus=duplicate`.
4. Record observed behavior in validation notes.

## 5. Metadata update (allowed fields)
1. Send PATCH `/projects/{projectId}` with only allowed metadata fields.
2. Confirm response status is 200 and fields are updated.
3. Confirm audit metadata is present in response.

## 6. Metadata update (protected fields included)
1. Send PATCH `/projects/{projectId}` including any protected field.
2. Confirm response is 400 validation failure.
3. Confirm no metadata changes were applied.

## 7. Soft-delete and retention
1. Send DELETE `/projects/{projectId}?reason=...`.
2. Confirm response status is 200 with deletion metadata and purge schedule.
3. Confirm purge schedule is exactly 30 days from deletion timestamp.
4. Confirm project no longer appears in active listing queries.

## 8. Static quality checks
1. Run formatting and lint checks for backend code.
2. Run type/static analysis checks.
3. Verify all checks pass before task execution proceeds.

## Validation Evidence Checklist
- Request/response captures for create, patch, delete scenarios.
- Error payload captures for protected-field patch and invalid CSV import.
- Proof that duplicate submission did not create unintended second project.
- Proof that scheduled purge aligns with 30-day policy.