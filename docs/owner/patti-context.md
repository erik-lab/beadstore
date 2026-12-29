# Owner context

Who the tool is for, what she is trying to do, and the constraints that follow.
Maintained as foundational material for the Owner Agent
([charter](agent-charters.md)).

**This is a living document, written from what has actually been observed.**
Where something is inference rather than something Patti said, it is marked as
such. An agent briefing itself from this file should treat the two differently.

---

## The people

**Patti** — shop owner and the tool's only real user. Runs a bead and jewelry
business: buys beads and findings from suppliers, holds them as stock, makes
finished pieces, and sells both.

**Erik** — developer. Builds the tool in evenings and weekends. Not a
full-time engineering team, and the design should never assume one.

The two are the entire user base. The app is internal; there is no
customer-facing surface.

---

## What the tool is for

Replacing whatever inventory tracking existed before with something that knows
the shop's actual shape: products bought in strands and containers, held in
drawers, consumed by finished pieces, listed for sale at prices that differ
from what they cost.

The through-line of every feature built so far is **reducing typing**. Import
Inventory, Order Email Scan and Quick Receive all exist to turn something that
already exists — a packing slip, an email, a photo of a stock count — into
inventory without re-keying it.

> *Inference, not stated:* this suggests the binding constraint on adoption is
> Patti's time and patience, not functionality. A feature that works but takes
> longer than the manual way will not get used. Worth testing against her
> directly rather than treating as established.

---

## Where things stand

Patti is **starting to work with the tool now** — entering test data,
importing sample files, forming opinions. This is the first real contact
between the tool and its user.

That phase shapes current priorities:

- Mistakes need to be cheap to undo. This is why the bulk purge exists
  ([ADR-0013](../decisions/0013-bulk-delete-is-a-purge.md)).
- Wrong guesses by the AI intake need to be visible before they become real
  ([ADR-0010](../decisions/0010-ai-intake-reviewed-before-commit.md)).
- Nothing in the data is irreplaceable yet. That ends soon, and some decisions
  are waiting on it — notably
  [ADR-0004](../decisions/0004-shared-database-no-production-separation.md),
  where local development and the deployed app still share one database.

---

## Known preferences and constraints

**Stated by Patti or Erik:**

- Patti's vocabulary, not the database's, on every screen. Internal enum
  values must never surface (`design/mvp-technical-design.md` §6a).
- Delete means delete when she asks for it — not archive wearing a different
  label.
- Two features deferred at design time were later requested by Patti and
  built: AI extraction/OCR and automated vendor import. Her priorities move;
  the deferred list is not frozen.

**Inferred from the build, not stated:**

- The tool is used on more than one device — a PWA install path exists and the
  product list is reachable on a phone. How much Patti actually uses it
  on a phone is unknown and worth asking; the tables are wide at phone width.

---

## What is still unknown

Enough that it is tracked separately — see
[`open-questions.md`](open-questions.md). The largest gaps:

- Her real starting inventory has not been loaded.
- No feedback yet on whether the product attributes match how she thinks about
  her stock.
- The Etsy integration has never run against a real shop.
