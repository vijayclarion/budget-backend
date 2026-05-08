# Data Model: Project Lifecycle Management

## Entity: Project
- Description: Core lifecycle object for studio project planning and operations.
- Fields:
  - id (string, immutable)
  - studioId (string, required)
  - name (string, required, 1..256)
  - studioLabel (string, optional)
  - icon (string, optional)
  - startMonth (string, format YYYY-MM, required for guided path)
  - monthCount (integer, range 1..120)
  - targetReleaseDate (string, format YYYY-MM, optional)
  - platforms (string array, optional)
  - pointPeople (string array, optional)
  - multiCurrency (boolean)
  - altCurrency (string, ISO currency code when multiCurrency=true)
  - creationPath (enum: blank, demo, wizard)
  - status (enum: active, deleted)
  - deletedAt (timestamp, nullable)
  - deletedBy (string, nullable)
  - deletionReason (string, nullable)
  - purgeEligibleAt (timestamp, nullable; deletedAt + 30 days)
  - createdAt (timestamp)
  - createdBy (string)
  - updatedAt (timestamp)
  - updatedBy (string)
- Validation rules:
  - name is required for all creation paths.
  - monthCount must be clamped or rejected outside 1..120.
  - status=deleted requires deletedAt, deletedBy, deletionReason, purgeEligibleAt.

## Entity: ContractedBudgetSummary
- Description: Project-level contracted cost categories supplied during wizard flow.
- Fields:
  - projectId (string, FK Project.id)
  - developmentCosts (decimal >= 0)
  - portingCosts (decimal >= 0)
  - externalCosts (decimal >= 0)
  - reserve (decimal >= 0)
  - contingency (decimal >= 0)
  - marketing (decimal >= 0)
  - totalProjectCosts (derived decimal)
- Validation rules:
  - totalProjectCosts = sum of all six categories.

## Entity: BudgetImportRow
- Description: Parsed and validated row from wizard CSV import.
- Fields:
  - id (string)
  - projectId (string, FK Project.id)
  - sectionId (string, required)
  - subsectionId (string, required)
  - roleOrItemLabel (string, required)
  - departmentOrCategory (string, optional)
  - personName (string, optional)
  - periodValues (map YYYY-MM -> decimal)
  - targetMode (enum: both, live, greenlit)
- Validation rules:
  - At least one valid period value is required.
  - Every period key must be parseable to YYYY-MM.
  - Invalid or unmappable rows reject wizard completion (fail-fast policy).

## Entity: ProjectMetadataUpdateRequest
- Description: Allowed metadata-only update payload for PATCH operation.
- Fields:
  - name (optional)
  - studioLabel (optional)
  - icon (optional)
  - targetReleaseDate (optional)
  - platforms (optional)
  - pointPeople (optional)
  - multiCurrency (optional)
  - altCurrency (optional)
- Validation rules:
  - Presence of protected fields (rows, ledger, phases, phaseAssignment,
    masterBudget, greenlit*) rejects the entire request.

## Entity: ProjectRetirementAudit
- Description: Audit record created during soft-delete lifecycle transition.
- Fields:
  - id (string)
  - projectId (string)
  - action (enum: retire)
  - actorId (string)
  - reason (string)
  - snapshotRef (string)
  - createdAt (timestamp)

## Relationships
- Project 1:1 ContractedBudgetSummary.
- Project 1:N BudgetImportRow.
- Project 1:N ProjectRetirementAudit.

## State Transitions
- active -> deleted:
  - Trigger: DELETE project request with reason.
  - Effects: create snapshot and audit, remove user-project associations,
    mark auxiliary project data deleted, set purgeEligibleAt = deletedAt + 30 days.
- deleted -> purged:
  - Trigger: retention window expiry and purge job.
  - Effects: irreversible data removal according to retention policy.