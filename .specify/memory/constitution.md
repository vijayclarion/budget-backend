<!--
Sync Impact Report
- Version change: N/A (template) -> 1.0.0
- Modified principles:
	- Template Principle 1 -> I. FastAPI + PostgreSQL Baseline
	- Template Principle 2 -> II. Simple Layered Architecture
	- Template Principle 3 -> III. Schema and Migration Discipline
	- Template Principle 4 -> IV. Operational Clarity
	- Template Principle 5 -> V. No Unit or Integration Test Suites
- Added sections:
	- Technology Standards
	- Workflow and Quality Gates
- Removed sections:
	- None
- Templates requiring updates:
	- ✅ updated .specify/templates/plan-template.md
	- ✅ updated .specify/templates/spec-template.md
	- ✅ updated .specify/templates/tasks-template.md
	- ✅ no command templates found at .specify/templates/commands/*.md
- Deferred TODOs:
	- None
-->

# GameBudgetRepo Constitution

## Core Principles

### I. FastAPI + PostgreSQL Baseline
All backend services MUST be implemented with FastAPI and MUST persist authoritative
application data in PostgreSQL. Teams MUST NOT introduce alternate backend frameworks
or primary databases without a constitution amendment.

Rationale: A fixed stack reduces operational variation and simplifies onboarding,
deployment, and long-term maintenance.

### II. Simple Layered Architecture
The codebase MUST use a small, explicit layered architecture: API layer,
application/service layer, and persistence layer. Each layer MUST have clear
responsibilities and stable interfaces. Cross-layer shortcuts and unnecessary
patterns MUST be avoided.

Rationale: Constrained structure improves readability and reduces coupling, making
the system easier to maintain.

### III. Schema and Migration Discipline
Every data model change MUST include a forward migration and rollback guidance.
Schema changes MUST be compatible with existing production data, and destructive
changes MUST include a documented migration plan before merge.

Rationale: Data durability is critical; disciplined migrations prevent outages and
irreversible data loss.

### IV. Operational Clarity
All endpoints MUST emit structured logs for request lifecycle and error conditions.
Errors MUST be normalized into consistent API responses. Health and readiness
endpoints MUST exist for deploy-time verification.

Rationale: Clear runtime signals enable fast diagnosis and safer operations.

### V. No Unit or Integration Test Suites
This project MUST NOT require or maintain unit test suites or integration test
suites. Quality validation MUST be performed through specification acceptance
scenarios, manual verification checklists, API contract review, and static quality
controls such as linting and type checks.

Rationale: The project prioritizes minimal process overhead and rapid iteration for
its current scope.

## Technology Standards

- Language runtime MUST target a current stable Python 3 release.
- API framework MUST be FastAPI.
- Primary relational database MUST be PostgreSQL.
- Database change management MUST use versioned migrations.
- Project dependencies MUST stay minimal and justified by direct feature need.

## Workflow and Quality Gates

- Every feature spec MUST define user scenarios and measurable acceptance criteria.
- Every plan MUST pass a Constitution Check before implementation begins.
- Pull requests MUST include:
	- architecture impact summary,
	- migration impact summary when data changes are present,
	- manual validation evidence mapped to acceptance scenarios.
- CI/CD quality gates MUST include linting, formatting, and type/static checks.
- Unit and integration test tasks MUST NOT be generated unless this constitution is
	amended.

## Governance

This constitution is the highest-priority project policy for engineering process
and architecture. In case of conflict, this document takes precedence over routine
workflow guidance.

Amendment process:
- Propose change in a dedicated constitution update.
- Document rationale, impacted principles, and migration implications.
- Obtain explicit maintainer approval before merge.

Versioning policy for this constitution follows semantic versioning:
- MAJOR: backward-incompatible governance or principle removals/redefinitions.
- MINOR: new principle/section or materially expanded guidance.
- PATCH: clarifications, wording updates, and non-semantic refinements.

Compliance review expectations:
- All planning and implementation artifacts MUST explicitly confirm constitution
	alignment.
- Reviewers MUST block merges that violate MUST statements in this document.

**Version**: 1.0.0 | **Ratified**: 2026-05-06 | **Last Amended**: 2026-05-06
