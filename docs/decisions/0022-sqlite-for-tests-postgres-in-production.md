# ADR-0022: SQLite in memory for tests, Postgres everywhere real

- **Date:** recorded 2026-12-29
- **Status:** Accepted, with a known blind spot
- **Decided by:** Erik
- **Reconstructed** from `backend/tests/conftest.py` and the migration
  conventions.

## Context

The test suite is 400 tests and runs on every change, on a Windows laptop and
in a cloud session. The real database is Supabase Postgres.

## Decision

`TEST_DATABASE_URL = "sqlite:///:memory:"`. Tests build their schema with
`Base.metadata.create_all` rather than running migrations.

The house migration conventions exist partly to keep this honest: `sa.Uuid()`
with Python-side defaults rather than Postgres-specific `gen_random_uuid()`,
JSON stored as `Text` with property accessors rather than a JSON column type,
and `Enum(..., native_enum=False)` so enums are check-constrained strings
rather than Postgres enum types.

## Rejected

| Option | Why not |
|---|---|
| Postgres for tests, via Docker or a service container | Adds Docker to a Windows development setup that is already the fragile part, and slows a 400-test suite that currently runs in ~30 seconds. |
| A shared Postgres test database | Tests stop being isolated and stop being parallelizable; one failed run poisons the next. |
| Testcontainers | Same Docker dependency, with more machinery. |
| Postgres-specific column types, tested only in production | Would make SQLite tests impossible and push the first real exercise of the schema to deploy time. |

## Consequences

The suite is fast and needs no services, which is why it actually gets run.

**The blind spot is real.** SQLite and Postgres differ in exactly the places
that bite: transaction isolation, concurrent writes, type coercion, and
constraint timing. A test passing here does not prove the migration will
apply cleanly against Supabase.

Two mitigations, both already in use. The conventions above keep the schema
inside the intersection of both databases. And migrations are applied against
the real database by hand, with the output read — the shared-database
arrangement ([ADR-0004](0004-shared-database-no-production-separation.md))
means that is unavoidable anyway.

The UI verification runs described elsewhere use a file-backed SQLite
database for the same reason.

## What would reverse this

A bug that reaches Patti and is traceable to a SQLite/Postgres divergence.
One would be enough to justify a Postgres test lane for the migration tests
specifically, even if the unit tests stayed on SQLite.
