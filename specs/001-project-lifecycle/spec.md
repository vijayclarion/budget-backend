# Feature Specification: Project Lifecycle Management

**Feature Branch**: `002-create-projects-spec`  
**Created**: 2026-05-06  
**Status**: Draft  
**Input**: User description: "Create from req/projects.md"

## Clarifications

### Session 2026-05-06

- Q: How long should soft-deleted projects be retained before purge? → A: 30 days
- Q: How should metadata updates behave when protected planning or budget fields are included? → A: Reject the entire metadata update request
- Q: How should duplicate project creation be handled? → A: Best-effort duplicate detection based on request contents only
- Q: How should guided project creation behave when imported CSV rows are invalid or unmappable? → A: Reject project creation until all imported rows are valid and mappable

## User Scenarios & Validation *(mandatory)*

### User Story 1 - Create a New Project (Priority: P1)

As a studio user, I want to create a new project from a blank template, demo template, or guided setup so that I can start planning and budgeting work with the right initial data.

**Why this priority**: Project creation is the entry point for the rest of the workflow and delivers the core business value on its own.

**Independent Validation**: A user can create a project through each available creation path and immediately see the expected project data, initial budget state, and landing destination.

**Acceptance Scenarios**:

1. **Given** a studio user starts a blank project, **When** they submit the minimum required information, **Then** the system creates a new project with default timeline, phases, budget structure, and project ownership metadata.
2. **Given** a studio user starts a demo project, **When** they confirm project creation, **Then** the system creates a new project populated with realistic sample data for exploration.
3. **Given** a studio user completes the setup wizard with project details, optional budget import, and optional contracted budget values, **When** they finish the wizard, **Then** the system creates a project using the supplied values, derives the remaining required project structure, and preserves imported budget data according to the selected import mode.
4. **Given** a studio user imports budget data during setup, **When** the imported file contains recognizable time columns, sections, and role metadata, **Then** the system maps the imported rows into the new project and adjusts the initial project timeline to match the imported data.
5. **Given** a project is created successfully, **When** the user is routed into the project workspace, **Then** the landing view reflects the creation path and entered data so the user can continue the most relevant next action.

---

### User Story 2 - Maintain Project Metadata (Priority: P2)

As a studio user, I want to update project metadata without disturbing financial and planning records so that I can keep project details current without corrupting the working budget.

**Why this priority**: Metadata changes are common operational work and must remain safe after project creation.

**Independent Validation**: A user can update allowed project details and confirm that protected planning and budget fields remain unchanged.

**Acceptance Scenarios**:

1. **Given** an existing project, **When** a user updates allowed metadata such as name, studio label, icon, target release date, supported platforms, point people, or currency settings, **Then** the system saves only those fields and returns the updated metadata with audit information.
2. **Given** an existing project with budget rows, phases, and locked planning data, **When** a user performs a metadata update, **Then** the system does not alter budget rows, phase assignments, contracted budget totals, or greenlit planning data.

---

### User Story 3 - Retire a Project Safely (Priority: P3)

As a studio user, I want to retire a project without losing accountability so that inactive projects are removed from active workflows while keeping recovery and audit options available.

**Why this priority**: Safe retirement protects data integrity and keeps active workspaces clean, but it depends on a project already existing.

**Independent Validation**: A user can retire a project, verify it no longer appears as active, and confirm that audit, recovery, and related cleanup actions were recorded.

**Acceptance Scenarios**:

1. **Given** an active project, **When** a user deletes it with a reason, **Then** the system marks the project as deleted, records who performed the action and why, and returns recovery information.
2. **Given** a deleted project with linked auxiliary data and user associations, **When** the deletion is processed, **Then** the system snapshots the project state, removes active project associations, and retires related auxiliary records consistently.

### Edge Cases

- What happens when a user submits project creation twice because of a repeated click or network retry?
- How does the system handle budget import files that contain partial month coverage, mixed section headers, or rows that cannot be mapped confidently?
- What happens when imported budget data implies a project duration outside the allowed range?
- How does the system behave when a metadata update request includes protected planning or financial fields?
- What happens when a user deletes a project that already has linked history, notes, ledger entries, or invoice queue data?

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: The system MUST allow authenticated studio users to create a new project through blank, demo, and guided setup paths.
- **FR-002**: The system MUST require a project name before a guided project can be completed.
- **FR-003**: The system MUST capture project details including studio label, start month, duration, currency settings, point people, target release timing, and supported platforms during guided setup.
- **FR-004**: The system MUST allow guided project creation to proceed without budget import data.
- **FR-005**: The system MUST allow guided project creation to proceed without contracted budget values and treat omitted cost categories as zero-valued inputs.
- **FR-006**: The system MUST support three budget import modes during guided setup: populate both working and approved planning data, populate only approved planning data, or populate only working planning data.
- **FR-007**: The system MUST detect and map recognizable budget import columns for timing, role or item labels, department or category, person name, section, and subsection context.
- **FR-008**: The system MUST update the initial project timeline from imported budget data when the imported data defines a recognizable date range.
- **FR-009**: The system MUST constrain project duration to the supported minimum and maximum range during project creation.
- **FR-010**: The system MUST initialize newly created projects with the full project structure required for budget planning, timeline management, and approved-plan tracking.
- **FR-011**: The system MUST initialize approved-plan values to mirror working-plan values when the creation flow indicates both should start with the same imported data.
- **FR-012**: The system MUST calculate and display total project cost during guided setup and review using the sum of all contracted budget categories.
- **FR-013**: The system MUST record project creation metadata including creator identity and creation timestamps.
- **FR-014**: The system MUST return a stable project identifier and location reference for each successful project creation.
- **FR-015**: The system MUST prevent duplicate project creation through best-effort duplicate detection based on repeated request contents.
- **FR-016**: The system MUST route the user to the most relevant post-creation workspace view based on the selected creation path and whether imported budget data or contracted budget values were provided.
- **FR-017**: The system MUST allow users to update only approved project metadata fields after creation.
- **FR-018**: The system MUST reject the entire metadata update request with a validation error when protected planning, budget, or approved-plan fields are included.
- **FR-019**: The system MUST return audit details when project metadata is changed.
- **FR-020**: The system MUST support project retirement through a soft-delete action that records deletion time, actor, reason, recovery information, and a purge deadline set 30 days after deletion.
- **FR-021**: The system MUST snapshot project state and write an audit record when a project is retired.
- **FR-022**: The system MUST remove active user-to-project associations when a project is retired.
- **FR-023**: The system MUST retire related auxiliary project data consistently when a project is retired.
- **FR-024**: The system MUST reject guided project creation when any imported CSV row is invalid or unmappable, and MUST return row-level validation errors so the user can correct the import and retry.

### Key Entities *(include if feature involves data)*

- **Project**: A studio-owned work item with identity, descriptive metadata, scheduling data, currency settings, planning structure, and lifecycle status.
- **Project Template Path**: The selected creation path that determines whether a project starts blank, with demo content, or through guided setup.
- **Project Setup Input**: User-provided creation data including basic details, imported budget rows, contracted budget values, and import mode.
- **Budget Import Row**: A parsed planning item containing section context, subsection context, descriptive metadata, and time-based values.
- **Contracted Budget Summary**: The set of contracted project cost categories and the derived total project cost shown during setup and review.
- **Project Metadata Update**: A restricted set of editable descriptive fields that can change without affecting planning or budget records.
- **Project Retirement Record**: The deletion outcome containing actor, reason, timestamps, recovery details, purge timing, and audit references.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: 95% of users can create a new project through any supported creation path in under 5 minutes without assistance.
- **SC-002**: 100% of successful metadata-only updates leave protected planning and budget values unchanged.
- **SC-003**: 95% of budget imports with supported column formats are mapped into a usable project budget structure without manual correction before first review.
- **SC-004**: 100% of successful project retirement actions produce an audit trail, recovery details, and removal from active project listings.
- **SC-005**: 90% of users land in a post-creation workspace view that matches their immediate next task on first attempt.

## Assumptions

- Users performing project creation, updates, and retirement are already authenticated and authorized within a studio context.
- Studio user lists and platform option lists already exist and can be selected during guided setup.
- Demo projects may use sample content, but production-created blank and guided projects should not rely on hard-coded example names or studio labels.
- Soft-deleted projects remain recoverable for 30 days after deletion and are eligible for purge after that retention window expires.
- Duplicate project creation protection relies on server-side best-effort detection of repeated request contents rather than a mandatory client-supplied idempotency key.
- Manual validation, acceptance-scenario review, and static quality checks are sufficient quality gates for this feature because automated unit and integration test suites are out of scope under the current constitution.