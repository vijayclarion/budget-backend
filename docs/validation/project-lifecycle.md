# Project Lifecycle Validation Log

## Scope
Manual validation evidence for project lifecycle behaviors (create, metadata patch, retire), including duplicate handling and routing directives.

## Create Flow Validation
- [ ] Blank create returns 201, Location header, routingDirective=workspace.setup
- [ ] Demo create returns 201, routingDirective=workspace.overview
- [ ] Wizard create with valid rows returns 201 and routingDirective=workspace.import-review or workspace.budget-model per input
- [ ] Wizard create with invalid/unmappable rows returns 400 with row-level details
- [ ] Duplicate submission inside configured window returns no new record and duplicateStatus=duplicate

## Metadata Patch Validation
- [ ] PATCH with only allowed metadata fields returns 200 and updated metadata values
- [ ] PATCH including protected fields returns 400 and no metadata mutation
- [ ] PATCH response includes updatedAt and updatedBy audit fields

## Retirement Validation
- [ ] DELETE returns 200 and includes deletion metadata
- [ ] scheduledPurgeAt is exactly 30 days after deletedAt
- [ ] Retirement response includes auditEntryId and restoreUrl
- [ ] Deleted project no longer appears in active listings

## Static Checks
- [x] Lint command passes
- [x] Static analysis command passes

## Evidence Notes
- Add request and response payload snippets for each scenario.
- Record any deviations and resolution notes.
