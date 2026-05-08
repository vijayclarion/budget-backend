# Tasks: Project Lifecycle Management

**Input**: Design documents from /specs/001-project-lifecycle/
**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/

**Validation**: This project excludes unit and integration test suites by constitution. Include manual validation and static analysis tasks only.

**Organization**: Tasks are grouped by user story to enable independent implementation and validation.

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Initialize backend project structure and development tooling.

- [X] T001 Create backend structure in backend/src/api/routes/, backend/src/api/schemas/, backend/src/services/, backend/src/persistence/, backend/src/models/, backend/migrations/
- [X] T002 Initialize backend project dependencies in backend/pyproject.toml
- [X] T003 [P] Configure formatting and linting in backend/pyproject.toml
- [X] T004 [P] Configure static typing and analysis in backend/pyproject.toml
- [X] T005 Add environment template and runtime variables in backend/.env.example

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Build shared API, persistence, and operational baseline required by all stories.

**⚠️ CRITICAL**: No user story work begins until this phase is complete.

- [X] T006 Configure SQLAlchemy async engine and session factory in backend/src/models/database.py
- [X] T007 Configure Alembic migration bootstrap in backend/alembic.ini and backend/migrations/env.py
- [X] T008 [P] Implement FastAPI app bootstrap and router registration in backend/src/main.py
- [X] T009 [P] Implement standard error response mapping in backend/src/api/errors.py
- [X] T010 [P] Implement structured request logging middleware in backend/src/api/middleware/logging.py
- [X] T011 Implement health and readiness routes in backend/src/api/routes/health.py
- [X] T012 Implement Project ORM model with lifecycle fields in backend/src/models/project.py
- [X] T013 [P] Implement ContractedBudgetSummary ORM model in backend/src/models/contracted_budget.py
- [X] T014 [P] Implement BudgetImportRow ORM model in backend/src/models/budget_import_row.py
- [X] T015 [P] Implement ProjectRetirementAudit ORM model in backend/src/models/project_retirement_audit.py
- [X] T016 Create foundational migration for core lifecycle tables in backend/migrations/versions/0001_project_lifecycle_foundation.py
- [X] T017 Implement common project repository base operations in backend/src/persistence/project_repository.py

**Checkpoint**: Foundation complete; user stories can proceed.

---

## Phase 3: User Story 1 - Create a New Project (Priority: P1) 🎯 MVP

**Goal**: Create projects via blank/demo/wizard paths with fail-fast CSV behavior, best-effort duplicate prevention, and deterministic post-creation routing behavior.

**Independent Validation**: Manual API validation confirms each creation path succeeds with expected defaults, invalid CSV rows block creation with row-level errors, duplicate retries do not create unintended records, and success responses include a stable post-creation routing signal.

### Implementation for User Story 1

- [X] T018 [P] [US1] Define create API schemas (blank/demo/wizard payload variants) in backend/src/api/schemas/project_create.py
- [X] T019 [P] [US1] Define routing directive response schema for create success in backend/src/api/schemas/project_create.py
- [X] T020 [P] [US1] Implement CSV parser and row validator service with fail-fast row error collection in backend/src/services/budget_import_validation_service.py
- [X] T021 [P] [US1] Implement duplicate fingerprint builder from create request content in backend/src/services/duplicate_detection_service.py
- [X] T022 [P] [US1] Implement duplicate detection lookup with configured evaluation window in backend/src/services/duplicate_detection_service.py
- [X] T023 [P] [US1] Implement contracted budget repository operations in backend/src/persistence/contracted_budget_repository.py
- [X] T024 [P] [US1] Implement budget import row repository operations in backend/src/persistence/budget_import_repository.py
- [X] T025 [US1] Implement project creation orchestration for blank/demo/wizard flows in backend/src/services/project_creation_service.py
- [X] T026 [US1] Apply duplicate decision outcomes (new vs duplicate) in create orchestration in backend/src/services/project_creation_service.py
- [X] T027 [US1] Implement deterministic routing directive selection by creation path and inputs in backend/src/services/project_creation_service.py
- [X] T028 [US1] Add creation decision reason logging for duplicate and routing outcomes in backend/src/services/project_creation_service.py
- [X] T029 [US1] Implement POST /projects endpoint wiring and response semantics in backend/src/api/routes/projects.py
- [X] T030 [US1] Return row-level CSV validation errors for unmappable rows in backend/src/api/routes/projects.py
- [X] T031 [US1] Add create-flow validation checklist steps for duplicate and routing behavior in docs/validation/project-lifecycle.md

**Checkpoint**: User Story 1 works independently and covers FR-001 through FR-016 and FR-024.

---

## Phase 4: User Story 2 - Maintain Project Metadata (Priority: P2)

**Goal**: Support metadata-only updates while rejecting protected fields in whole-request fail-fast mode.

**Independent Validation**: Manual API validation confirms allowed metadata updates persist, protected fields cause full request rejection, and audit metadata is returned.

### Implementation for User Story 2

- [X] T032 [P] [US2] Define metadata PATCH request and response schemas in backend/src/api/schemas/project_patch.py
- [X] T033 [P] [US2] Implement protected-field detection utility for patch requests in backend/src/services/protected_field_guard_service.py
- [X] T034 [P] [US2] Implement metadata-only repository update operation in backend/src/persistence/project_repository.py
- [X] T035 [US2] Implement metadata update service with whole-request rejection semantics in backend/src/services/project_metadata_service.py
- [X] T036 [US2] Implement PATCH /projects/{projectId} endpoint behavior in backend/src/api/routes/projects.py
- [X] T037 [US2] Add metadata patch validation checklist steps in docs/validation/project-lifecycle.md

**Checkpoint**: User Story 2 works independently and covers FR-017 through FR-019.

---

## Phase 5: User Story 3 - Retire a Project Safely (Priority: P3)

**Goal**: Soft-delete projects with retention scheduling, audit snapshot links, and cleanup of active associations.

**Independent Validation**: Manual API validation confirms delete behavior sets 30-day purge schedule, writes retirement audit metadata, and removes project from active views.

### Implementation for User Story 3

- [X] T038 [P] [US3] Define retirement response schema in backend/src/api/schemas/project_retire.py
- [X] T039 [P] [US3] Implement retirement audit persistence operations in backend/src/persistence/project_retirement_audit_repository.py
- [X] T040 [P] [US3] Implement user-project association cleanup operation in backend/src/persistence/project_association_repository.py
- [X] T041 [P] [US3] Implement auxiliary project data retirement operation in backend/src/persistence/project_auxiliary_repository.py
- [X] T042 [US3] Implement project retirement orchestration with 30-day purge scheduling in backend/src/services/project_retirement_service.py
- [X] T043 [US3] Implement DELETE /projects/{projectId} endpoint behavior in backend/src/api/routes/projects.py
- [X] T044 [US3] Add retirement and purge-window validation checklist steps in docs/validation/project-lifecycle.md

**Checkpoint**: User Story 3 works independently and covers FR-020 through FR-023.

---

## Phase 6: Polish & Cross-Cutting Concerns

**Purpose**: Contract alignment, documentation finalization, and full validation evidence.

- [X] T045 [P] Align API contract schemas and examples with implemented behavior in specs/001-project-lifecycle/contracts/projects-api.openapi.yaml
- [X] T046 [P] Update manual quickstart validation flow and expected outcomes in specs/001-project-lifecycle/quickstart.md
- [ ] T047 Run full quickstart validation and record request/response evidence in docs/validation/project-lifecycle.md
- [X] T048 [P] Perform code cleanup and dead-path removal across backend/src/
- [X] T049 Verify linting and static analysis pass for backend project configuration in backend/pyproject.toml

---

## Dependencies & Execution Order

### Phase Dependencies

- **Phase 1 (Setup)**: No dependencies.
- **Phase 2 (Foundational)**: Depends on Phase 1 and blocks all user stories.
- **Phase 3 (US1)**: Depends on Phase 2 and is MVP scope.
- **Phase 4 (US2)**: Depends on Phase 2; may proceed in parallel with US1 if shared files are coordinated.
- **Phase 5 (US3)**: Depends on Phase 2; may proceed in parallel with US1/US2 if shared files are coordinated.
- **Phase 6 (Polish)**: Depends on completion of targeted user stories.

### User Story Dependencies

- **US1 (P1)**: No dependency on US2 or US3 after foundation.
- **US2 (P2)**: No strict dependency on US1, but shares route and repository surfaces.
- **US3 (P3)**: No strict dependency on US1/US2, but shares route and repository surfaces.

### Within Each User Story

- Schemas and utilities before service orchestration.
- Service orchestration before route wiring.
- Route wiring before manual validation updates.

### Parallel Opportunities

- Setup tasks marked [P] can run in parallel.
- Foundational model tasks T013-T015 can run in parallel.
- US1 prep tasks T018-T024 can run in parallel before orchestration tasks T025-T027.
- US2 prep tasks T032-T034 can run in parallel before T035 and T036.
- US3 prep tasks T038-T041 can run in parallel before T042 and T043.

---

## Parallel Example: User Story 1

```bash
Task: "Define create API schemas (blank/demo/wizard payload variants) in backend/src/api/schemas/project_create.py"
Task: "Define routing directive response schema for create success in backend/src/api/schemas/project_create.py"
Task: "Implement CSV parser and row validator service with fail-fast row error collection in backend/src/services/budget_import_validation_service.py"
Task: "Implement duplicate fingerprint builder from create request content in backend/src/services/duplicate_detection_service.py"
Task: "Implement duplicate detection lookup with configured evaluation window in backend/src/services/duplicate_detection_service.py"
Task: "Implement contracted budget repository operations in backend/src/persistence/contracted_budget_repository.py"
Task: "Implement budget import row repository operations in backend/src/persistence/budget_import_repository.py"
```

## Parallel Example: User Story 2

```bash
Task: "Define metadata PATCH request and response schemas in backend/src/api/schemas/project_patch.py"
Task: "Implement protected-field detection utility for patch requests in backend/src/services/protected_field_guard_service.py"
Task: "Implement metadata-only repository update operation in backend/src/persistence/project_repository.py"
```

## Parallel Example: User Story 3

```bash
Task: "Define retirement response schema in backend/src/api/schemas/project_retire.py"
Task: "Implement retirement audit persistence operations in backend/src/persistence/project_retirement_audit_repository.py"
Task: "Implement user-project association cleanup operation in backend/src/persistence/project_association_repository.py"
Task: "Implement auxiliary project data retirement operation in backend/src/persistence/project_auxiliary_repository.py"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1 (Setup).
2. Complete Phase 2 (Foundational).
3. Complete Phase 3 (US1).
4. Validate US1 independently with manual/API scenarios before expanding scope.

### Incremental Delivery

1. Deliver US1 (project creation and routing behavior).
2. Deliver US2 (safe metadata updates).
3. Deliver US3 (retirement lifecycle).
4. Apply polish tasks and full validation evidence capture.

### Parallel Team Strategy

1. Team aligns on setup and foundation.
2. Developer A: US1, Developer B: US2, Developer C: US3.
3. Sequence merges touching backend/src/api/routes/projects.py to avoid conflicts.

---

## Notes

- All tasks follow the required checklist format: - [ ] T### [P?] [US#?] Description with file path.
- User story tasks include mandatory [US#] labels.
- Automated unit and integration tests are intentionally excluded per active constitution.
