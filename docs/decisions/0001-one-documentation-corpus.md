# ADR-0001: One documentation corpus, not split by audience

- **Date:** 2026-12-29
- **Status:** Accepted
- **Decided by:** Erik, after asking whether design docs should be separated
  into an Owner Agent set and a Designer/Builder set

## Context

Two agents are planned (see
[`../owner/agent-charters.md`](../owner/agent-charters.md)). The Owner Agent
needs deep knowledge of the system and the reasoning behind it. The question
was whether the existing ~2,600 lines of design docs should be cut into an
owner-facing set and a builder-facing set.

The evidence against splitting was in the docs themselves.
`design/inventory-intake.md` alternates between the two registers section by
section: *The requirement*, *Gap flagging*, *Voice* and *Re-importing the same
source* are owner-grade; *The schema has a budget of 16 nullable fields*, *A
400 is never transient* and *API* are builder-grade. They are adjacent because
they depend on each other — "Re-importing the same source" is only true
because of the exact-match rule described two sections earlier.

## Decision

Keep one corpus in `design/`, serving both audiences. Add two things that do
not exist rather than re-cutting what does:

- `decisions/` — this directory, for rationale and rejected options.
- `owner/` — owner context, vocabulary and open questions, which have a
  genuinely different lifecycle from design docs.

Route by index and by document, not by physical separation.

## Rejected

| Option | Why not |
|---|---|
| Split each design doc into owner and builder halves | The seam runs *inside* documents, not between them. 13 docs become 26, with cross-references that must agree. The owner half becomes an assertion stripped of its support. |
| Maintain a separate owner-facing summary corpus | Two copies drift, and the summary always loses: nobody updates it while fixing a schema bug. A stale owner corpus is worse than none, because it is wrong with authority. |
| Tag each document with a single audience | Assumes the question can be predicted. "Can we add a supplier contact field?" is an owner question answered from the data model and migration conventions. Owner questions routinely bottom out in technical material. |

## Consequences

Builder docs stay dense and technical, which is right for them, and the Owner
Agent will have to read technical material. That is accepted: the charter asks
for an agent with deep technical knowledge, not a translation layer over a
simplified corpus.

Audience routing becomes a retrieval concern — an index and per-document
framing — rather than a storage one. `docs/README.md` is that index.

## What would reverse this

If the corpus grows past roughly 10,000 lines, or if the Owner Agent is
observed retrieving builder minutiae in place of the owner-grade answer often
enough to degrade its replies, revisit. The fix at that point is likely
per-document metadata and better retrieval, not a physical split — a split
should only win if the two audiences' material genuinely stops depending on
each other, which is not the current shape.
