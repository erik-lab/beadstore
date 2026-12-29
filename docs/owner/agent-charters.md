# Agent charters

Two agents are planned. **Neither is built.** This document is the standing
statement of what each is for, so the knowledge base can be maintained toward
it rather than retrofitted later.

The Owner Agent is the reason `docs/decisions/` exists.

---

## The Helper Agent

**Status:** planned, not scheduled. Explicitly not needed until the tool itself
has been through refinement with Patti.

A chat-style assistant inside the Patti Back Office UI, offering advice,
guidance, help and background on using the tool and on designing a catalog.

### What it is for

- How do I use this screen?
- What's the difference between archiving and deleting?
- How should I categorize this bead?
- What makes a good catalog listing?
- Help me discover and report on what's in my inventory.

### Hard limits

- **Never makes changes to the system.** Read-only in effect, advisory in role.
- **Never sees the code.**
- **Never sees the database.**

It may be given tools that help the owner **discover, report and automate** —
but the acting stays with the owner. A tool that drafts a report is in scope; a
tool that edits a product is not.

### Why those limits

An assistant that can advise and also act is an assistant whose mistakes are
expensive. Keeping it advisory means a wrong answer costs a moment of
confusion, not a corrupted catalog. It also means it can be deployed to Patti
without a trust-building period.

### What it would need

Owner-grade material: this directory, the UI terminology mapping
(`design/mvp-technical-design.md` §6a), the PWA install instructions, and the
owner-facing sections of the design docs. Not the ADRs — those are about why
the system is built as it is, which is the Owner Agent's concern, not the
shop owner's.

---

## The Owner Agent

**Status:** planned, not scheduled. Documentation is being accumulated for it
now, which is this directory's main purpose.

The virtual product owner for the tool. The primary interface between Patti
and the development and support resources (Erik, Claude, and possibly other
agents).

### What it is for

- Translating Patti's requests into detailed requirements and tests.
- Answering "why is it like that?" and "could it work differently?" with real
  knowledge of the system's constraints and history.
- Saying what changes are possible, what are advisable, and what have already
  been considered and rejected.
- Facilitating and brokering two-way conversations **over long periods** —
  holding the thread of a discussion that spans weeks.

### Where it lives

**Not in the tool UI.** Kept separate from Patti Back Office. It is a
development-process participant, not a product feature.

### What it needs to know

This is the demanding part, and it is what the knowledge base is being built
to supply:

| Needs | Where it comes from |
|---|---|
| How the system works | `docs/design/` |
| **Why it is the way it is** | `docs/decisions/` — the reason that directory exists |
| What has already been rejected, and why | `docs/decisions/`, the Rejected section of each |
| The owner's goals and constraints | [`patti-context.md`](patti-context.md) |
| Shared vocabulary | [`glossary.md`](glossary.md) |
| What is currently undecided | [`open-questions.md`](open-questions.md) |
| Current state of the code and data | Read-only access to the repository and database |

### Access

Read-only to the code repository and the database, to understand the system
and ground its answers in what is actually there rather than what the docs
claim.

Read-only is not a formality. An agent that can translate a request into
requirements and also implement them is an agent with no review step, and the
review step is where Erik's judgment enters. The separation keeps the Owner
Agent's output reviewable: requirements and tests, which a person reads before
anything is built.

### What makes this hard

Two things, worth stating plainly before anyone starts building it:

**Durable memory across long periods.** A conversation that resumes after
three weeks needs to recall what was agreed, what is pending, and what Patti
said she wanted in March. That is a state problem, not a prompt problem, and
`open-questions.md` is the beginning of the answer — a durable, editable
record rather than something held in a context window.

**Faithful brokering.** An intermediary that smooths over disagreement is
worse than no intermediary. If Erik says a thing is expensive and Patti says
it is essential, the Owner Agent's job is to carry both accurately, not to
synthesize a compromise neither asked for.
