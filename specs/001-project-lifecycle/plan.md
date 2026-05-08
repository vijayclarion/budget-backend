# Implementation Plan: Project Lifecycle Management

**Branch**: `002-create-projects-spec` | **Date**: 2026-05-06 | **Spec**: [spec.md](./spec.md)
**Input**: Feature specification from `/specs/001-project-lifecycle/spec.md`

**Note**: This template is filled in by the `/speckit.plan` command. See `.specify/templates/plan-template.md` for the execution workflow.

## Summary

Implement a project lifecycle backend centered on project creation (blank, demo,
guided setup with CSV import), safe metadata updates, and soft-delete retirement.
The technical approach uses a simple FastAPI + PostgreSQL layered service design,
best-effort duplicate detection, strict metadata field protection, 30-day soft-delete
retention, and fail-fast CSV import validation with row-level error feedback.

## Technical Context

**Language/Version**: Python 3.11  
**Primary Dependencies**: FastAPI, Pydantic v2, SQLAlchemy 2.0, asyncpg, Alembic  
**Storage**: PostgreSQL  
**Testing**: No unit/integration suites; manual acceptance validation + static checks  
**Target Platform**: Linux containerized API service
**Project Type**: Web service (backend API)  
**Performance Goals**: p95 create/update/delete API responses under 300 ms at normal load  
**Constraints**: Simple layered architecture, strict protected-field enforcement,
30-day soft-delete retention, best-effort duplicate detection without mandatory
idempotency key, fail-fast CSV validation  
**Scale/Scope**: Studio-scale internal operations for project lifecycle endpoints,
dozens to low-thousands of projects per studio

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

- Stack gate: PASS. Technical context fixes FastAPI + PostgreSQL as baseline.
- Architecture gate: PASS. Design uses API -> service -> persistence layering with
  explicit boundaries.
- Data gate: PASS. Data model and contracts require migration-managed schema changes.
- Operations gate: PASS. Contracts and quickstart include normalized errors,
  structured logging requirements, and health/readiness behavior.
- Quality gate: PASS. Plan excludes unit/integration suites and uses manual
  validation and static checks per constitution.

Post-design re-check:
- Stack gate: PASS.
- Architecture gate: PASS.
- Data gate: PASS.
- Operations gate: PASS.
- Quality gate: PASS.

## Project Structure

### Documentation (this feature)

```text
specs/001-project-lifecycle/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   └── projects-api.openapi.yaml
└── tasks.md
```

### Source Code (repository root)

```text
backend/
├── src/
│   ├── api/
│   │   └── routes/
│   ├── services/
│   ├── persistence/
│   ├── models/
│   └── main.py
└── migrations/

docs/
└── validation/
```

**Structure Decision**: Use a backend-only web service structure with strict layered
separation to keep implementation simple and maintainable while matching the
constitution stack constraints.

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| None | N/A | N/A |
