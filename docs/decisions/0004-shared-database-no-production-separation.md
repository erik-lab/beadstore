# ADR-0004: Local and deployed share one database

- **Date:** recorded 2026-12-29; decided during build, reaffirmed when raised
- **Status:** Accepted, with known risk
- **Decided by:** Erik, who deferred separation when it was raised

## Context

The app runs in two places: Erik's laptop and Render. Both point at the same
Supabase Postgres database and the same storage bucket. The root README calls
this a "pseudo production environment".

This was raised explicitly as a risk and deferred rather than overlooked.

## Decision

One database, one bucket, shared between local development and the deployed
app, until there is real data worth protecting.

## Rejected

| Option | Why not |
|---|---|
| Separate dev and production databases | The right answer eventually, and not free: a second Supabase project, a second bucket, a second set of credentials, migrations run twice, and seed data kept in step. Deferred, not dismissed. |
| Local SQLite for development | Diverges from Postgres in exactly the places that bite — enum handling, JSON operators, constraint behaviour. The test suite does use SQLite, which is a deliberate, narrower trade. |
| A local Postgres in Docker | Closest technically, but adds Docker to a Windows development setup that is already the fragile part (see the pip/TLS troubleshooting in the README). |

## Consequences

**Local development can destroy deployed data.** There is no safety margin. A
migration tried locally is a migration applied to the live database. A seed
script run carelessly writes to the same rows Patti is looking at. The
[bulk purge](0013-bulk-delete-is-a-purge.md) deletes from the same database
whether it is clicked locally or on Render.

In exchange, there is no drift: what works locally works deployed, because
they are the same thing. For a project maintained in evenings by one person,
that has been worth a lot.

## What would reverse this

Patti's real starting inventory landing in the system. The moment the data
represents work that cannot be recreated by re-running a script, the risk
stops being theoretical and separation becomes the next piece of
infrastructure work. **This is close**: Patti is actively entering test data
now, and real data follows.
