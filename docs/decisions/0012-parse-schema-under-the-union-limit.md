# ADR-0012: Hold the parse schema under the union limit, don't chase a model

- **Date:** 2026-12-29
- **Status:** Accepted
- **Decided by:** Erik and the coding agent, after three failed attempts

## Context

Import Inventory began failing with `AI parsing failed (400)` on every source,
including a one-line typed sentence. The intake parse schema uses structured
outputs, and nullability is its whole design: a null becomes a flagged gap on
the review screen (see [ADR-0010](0010-ai-intake-reviewed-before-commit.md)),
so almost every field was declared `["string", "null"]`.

That produced **29 union-typed parameters**. The API's limit is **16**.

This took three attempts, and the wrong turns are the useful part:

1. **Changed the model** from `claude-haiku-4-5` to `claude-haiku-5-5`, on a
   misreading of the docs. The page headed "Claude 5.5 and earlier" in fact
   covers *every model numbered 5.5 or lower* and names Haiku 5.5 explicitly.
   The limit applied to the new model too.
2. **Fixed a real but separate bug** found only because step 1 had added
   logging of the upstream message: an `enum` cannot sit beside a union type
   array. It must be one branch of an `anyOf`, with `{"type": "null"}` as the
   other.
3. **Cut the unions**: the 15 product attributes became plain strings, taking
   the count from 29 to 14.

## Decision

Keep the request inside the documented limit on **any** model, rather than
selecting a model that tolerates a larger schema.

Attributes are plain strings with "use an empty string if the source does not
state it" in each description. `intake_service._clean()` already maps `""` and
`null` alike to `None`, so nothing downstream can tell the difference and gap
flagging is unaffected.

## Rejected

| Option | Why not |
|---|---|
| Pick a model with a higher limit | Makes model choice load-bearing for correctness. Any future model switch — for cost, availability, or a deprecation — silently breaks the feature. This was attempted first and was wrong. |
| Split into two requests | Two calls, two failure modes, and the attributes need the same context as the row they belong to. |
| Drop gap flagging and make everything required | Gives up the feature that makes the review screen worth having. |
| Nest attributes to reduce the count | The limit counts parameters across the whole request, not per level. |

## Consequences

The model is now a **cost** choice rather than a correctness one, which is how
it should be. Haiku 5.5 is roughly a tenth of Haiku 4.5's price per token.

The schema has a **budget**: 14 of 16 unions used, 2 remaining. Adding a
nullable field to the parse schema is no longer free, which ties back to
[ADR-0005](0005-fixed-attribute-columns-not-eav.md) — adding a product
attribute now touches the parse schema's budget too.

Guarded by an offline validator in `tests/test_inventory_intake.py` that
checks the documented rules *and* the documented limits, after the first
version of it checked only the rules and therefore missed this exact problem.

A 400 from this endpoint is now reported as "misconfigured on the server,
retrying won't help", because a 400 here always means this code sent something
invalid — it is never transient.

## What would reverse this

The limit being raised across models, or the parse schema needing more than
16 nullable fields for a genuine reason. Neither changes the principle that
the request should be valid on any model.
