# Open questions

Things genuinely undecided or unverified, and who they are waiting on. This is
the durable form of "we should ask Patti about that" — a note in a chat
transcript disappears; this does not.

Keep it honest: remove an item when it is answered, and record the answer
where it belongs (a decision record, a design doc, or
[`patti-context.md`](patti-context.md)). An entry that has sat here for months
is itself information.

*Last reviewed: 2026-12-29*

---

## Waiting on Patti

| Question | Why it matters |
|---|---|
| **Starting inventory** — her real stock has not been loaded. | Everything so far is tested against invented data. Volume, naming habits and attribute spread are all unknown until real data lands. |
| **Do the product attributes match how she thinks about stock?** | The attribute set was derived from a taxonomy survey, not from her. Changing it later touches the model, a migration, the parse schema's union budget, the review screen and the product form — see [ADR-0005](../decisions/0005-fixed-attribute-columns-not-eav.md). |
| **How much does she use this on a phone?** | A PWA install path exists. The data tables overflow horizontally at phone width (measured: 747px of content in a 390px viewport). Whether that is worth fixing depends entirely on the answer. |
| **Is the import review screen fast enough to be worth using?** | The whole intake feature is a bet that reviewing is faster than typing. Untested against a real user with a real stack of invoices. |

## Waiting on Erik

| Question | Why it matters |
|---|---|
| **Is the root-level venv deliberate?** | The README documents a `backend/`-local virtualenv; Erik's machine has it at the repository root. The documented commands therefore do not match his setup. Asked, not yet answered. Low stakes, but it means the setup instructions are wrong for the only person following them. |
| **When is go-live, and what is the pre-flight list?** | [ADR-0013](../decisions/0013-bulk-delete-is-a-purge.md) is scheduled for removal at go-live, and [ADR-0004](../decisions/0004-shared-database-no-production-separation.md) needs resolving before real data lands. Both need a trigger date. |
| **Is the test coverage inversion worth correcting?** | Core CRUD — the part Patti uses daily — is the *least* tested: purchase orders 4 tests, catalog listings 4, inventory units 5, receiving 8. The newer features have ten to twenty times as many (product images 87, intake 84). Found while mapping [`system-as-built.md`](../design/system-as-built.md); not yet raised as work. |

## Unverified against reality

Things built and tested, but never exercised against the real external system.

| Item | Status |
|---|---|
| **Etsy integration** | Driven entirely against a local simulator. Needs a real Developer Portal app and a real shop. `updateListing`'s `state` parameter is unverified. |
| **Mold Designer geocoding** | A live place-name lookup through Nominatim has never run — testing used coordinates and bounding boxes, which skip the geocoder entirely. |
| **Render's outbound network** | Unconfirmed whether the deployed service can reach `gis.ngdc.noaa.gov` and `nominatim.openstreetmap.org`. The Mold Designer does not work in production if it cannot. |
| **Import quality on real sources** | The three sample files in `docs/samples/` parse correctly. Real supplier paperwork is messier and more varied. |

## Offered, not done

Work that was proposed and neither accepted nor refused. Listed so it is not
silently forgotten, and not treated as committed.

- `--prune-missing` for `check_product_images`.
- A backfill script to reprocess existing photos at the current sizing.
- Rewriting the README's setup commands to match a root-level venv (blocked on
  the question above).
