# Research: Project Lifecycle Management

## Decision 1: Runtime and API stack
- Decision: Use Python 3.11 with FastAPI.
- Rationale: Python 3.11 and FastAPI provide strong ecosystem maturity,
  straightforward request validation, and low cognitive overhead for a
  CRUD-heavy internal API.
- Alternatives considered:
  - Python 3.12: rejected for this phase to avoid potential package edge cases.
  - Flask: rejected because it requires more manual API schema and validation work.

## Decision 2: Persistence and data access
- Decision: Use PostgreSQL with SQLAlchemy 2.0 + asyncpg and Alembic migrations.
- Rationale: This combination is reliable for relational lifecycle data, supports
  migration discipline, and keeps implementation patterns familiar and maintainable.
- Alternatives considered:
  - Raw SQL only: rejected due to maintainability cost for evolving domain logic.
  - Alternate ORMs: rejected to avoid adding ecosystem variance.

## Decision 3: Architecture boundary
- Decision: Enforce API -> service -> persistence layering.
- Rationale: Clear boundaries reduce coupling and make behavior easier to reason
  about during maintenance.
- Alternatives considered:
  - Route handlers directly querying database: rejected due to cross-layer coupling.

## Decision 4: Duplicate create behavior
- Decision: Implement best-effort duplicate detection from request contents; do not
  require a client-provided idempotency key.
- Rationale: Aligns with clarified requirement while minimizing API friction.
- Alternatives considered:
  - Mandatory idempotency key: rejected because it increases client burden and was
    explicitly not chosen in clarification.

## Decision 5: Metadata update protection
- Decision: Reject entire metadata PATCH request when protected fields are present.
- Rationale: Fail-fast behavior prevents silent misuse and preserves data integrity.
- Alternatives considered:
  - Ignore protected fields: rejected because it can hide client bugs.

## Decision 6: Retirement retention policy
- Decision: Soft-delete retention is fixed at 30 days before purge eligibility.
- Rationale: Satisfies recovery needs while limiting stale retained records.
- Alternatives considered:
  - 90/180-day retention: rejected by clarification.
  - No auto-purge: rejected by clarification.

## Decision 7: CSV import failure strategy
- Decision: Reject guided project creation if any imported CSV row is invalid or
  unmappable, and return row-level error details.
- Rationale: Avoids partial project state and simplifies operational support.
- Alternatives considered:
  - Partial import with warnings: rejected due to ambiguous state handling.
  - Create project without import rows: rejected by clarification.

## Decision 8: Quality and validation approach
- Decision: Use manual acceptance validation, API contract review, and static
  checks; exclude unit and integration test suites.
- Rationale: Required by constitution and consistent with project process choices.
- Alternatives considered:
  - Unit/integration automation: out of scope under current constitution.