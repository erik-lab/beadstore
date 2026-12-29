# Inventory Intake (Import Inventory)

## The requirement

Patti sources inventory from whatever the supplier or the moment hands her:
vendor spreadsheets, order emails, Word documents, PDF invoices, photos of
packing slips, and notes she writes (or says) to herself. Her ask:

- accept input from **any** of those sources
- take a **best-efforts** pass at populating a preliminary set of records
- **flag what's missing**
- let her **edit before anything is committed** to the database
- let her **speak** an entry and have it parsed the same way as a document

## The shape of the solution

One funnel, not one importer per format.

```
spreadsheet ─┐
Word doc ────┤
pasted note ─┼──→ extract to text ──┐
dictation ───┘                      ├──→ one AI parse ──→ draft rows ──→ review/edit ──→ commit
PDF / photo ────────────────────────┘                      (staged)        (gaps flagged)   │
                                     (sent to the model natively)                           ▼
                                                                            products + inventory_units
```

Every source becomes either text or a native document/image block, and then
goes through **the same parser** into the same staging tables. That's what
makes "speak an entry and have it parsed like a document" true rather than a
separate feature: dictation is transcribed in the browser and posted as text.

### Why staging tables rather than a draft in the browser

Parsed records are parked in `inventory_intake_batches` / `inventory_intake_rows`
until explicitly committed. The alternative — hold the draft in the browser and
post finished records — was rejected because:

- a 60-row spreadsheet review is not a single sitting; it has to survive a
  closed tab, and a different device
- the gap flags have to be computed by the same code that enforces them at
  commit, or they drift
- a partial commit (12 rows good, 3 still murky) needs somewhere for the 3 to
  live

### Why names, not IDs, in the staging rows

The parser produces words ("Fire Mountain Gems"), and the reviewer edits
words. Resolving those to `category_id` / `vendor_id` / `location_id` /
`product_id` happens once, at commit, where it can fail per row with a
readable reason. `unit_type` is a plain string in staging for the same reason:
a bad guess should reach the review screen to be corrected, not fail an insert.

## Gap flagging

`compute_missing_fields()` is the single source of truth, recomputed on every
write and **never accepted from the client**. A row with no missing fields is
a row that will commit. Required:

| Field | Why |
|---|---|
| `product_name` | unless the row matched an existing product |
| `category_name` | `products.category_id` is NOT NULL; skipped when matched |
| `quantity` | must be > 0 |
| `unit_type` | must be a real `UnitType` value |
| `received_date` | `inventory_units.received_date` is NOT NULL |

Anything else the parser didn't find is simply absent — it doesn't block a
commit, because a bead with no recorded finish is still a bead.

The model is instructed to emit `null` rather than guess. A null becomes a
flagged gap, which is useful; a plausible-looking invention is not.

## Per-field match indicators

The batch-level `will_create` list says *that* a new vendor would appear; it
doesn't say *which row* has the odd spelling. So each row also carries a
per-field verdict (`name_matches`) for the four names that resolve to master
data — product, category, vendor, location:

| Verdict | Shown as | Means |
|---|---|---|
| `existing` | muted "on file" | matches something already on file, case-insensitively |
| `new` | amber "new" + amber field text | nothing matches, so committing creates it |
| `ambiguous` | red "matches more than one" | the name matches 2+ active products, so it can't be auto-matched |

A blank field gets no verdict rather than a misleading "new".

`new` is deliberately *not* styled as an error — creating a new vendor is
often exactly right. It's colored, not outlined, to distinguish it from the
"needed" outline that marks a genuine blocker.

Resolved in **bulk**: a handful of statements for the whole batch rather than
four queries per row, so a 200-row review doesn't become a thousand round
trips. Products are counted rather than just matched, because two products
sharing a name is ambiguity for the reviewer to settle.

### Re-matching on edit

For the indicator to be honest, correcting a name has to re-run the match —
otherwise fixing "8mm Rnd Czech Gls" to "8mm Round Czech Glass" would change
the text while the badge kept saying "new", and the commit would create a
duplicate product anyway. So:

- Editing `product_name` or `category_name` re-resolves `matched_product_id`.
  A renamed row gives up a previous *auto*-match, since that match described a
  different name. An explicit `matched_product_id` sent in the same request
  wins.
- A bulk category fill re-resolves only rows that aren't already tied to a
  product — filling in a category shouldn't undo a deliberate pick. This is
  genuinely useful: a source with no category column can't have its product
  names scoped until the category is set.

## Commit semantics

- Each row commits in **its own savepoint**, so one bad row can't discard the
  rest of the import. Failures come back with `commit_error` set and stay in
  the batch for another try.
- Error text is written *outside* the savepoints — a rollback would otherwise
  undo the very explanation the reviewer needs.
- An exact name match against an existing active product (within the category,
  case-insensitive) sets `matched_product_id`, so re-importing a familiar item
  **adds stock** instead of creating a near-duplicate product. Two matches is
  ambiguity, and is left for the reviewer rather than resolved by guessing.
- Categories, vendors and locations are matched case-insensitively and created
  if absent. Because that's how you end up with "Fire Mtn Gems" *and* "Fire
  Mountain Gems", the review screen lists exactly what would be created
  (`will_create`) before the commit, so a typo gets fixed instead of enshrined.
- Subtypes are scoped to a category and curated, so an unrecognized one becomes
  `custom_subtype` — the same thing the product form does for "Other".
- A SKU already in use is dropped rather than failing the row: the stock is the
  point, the code is a bonus, and `products.sku` is UNIQUE.

## Staging and the audit log

`AuditMixin` does two jobs: stamping who touched a record, and writing the
audit trail. Staging rows want only the first — a 100-row import plus its edits
would bury the entries that matter. Both intake models set `__audit__ = False`
(a new opt-out honored by the `before_flush` listener) and still get
`created_by`/`updated_by`. The products and inventory units a commit creates
are audited as usual, which is the record that matters.

## Voice

Transcription is **browser-side**, via the Web Speech API, not a server audio
upload:

- the audio never leaves her machine
- no audio upload, storage or transcription service to pay for or secure
- the result is plain text, so it goes through the identical parser

The trade-off is browser support: Chrome, Edge and Safari yes, **Firefox no**.
The page checks for the API and, when it's absent, says so and points at the
text box — which costs nothing, because the text box is already there for
pasting. Dictation is continuous with interim results, so she can speak several
items in one go and watch the words land, then tidy the wording before parsing.

A batch dictated this way is recorded as `source_kind='voice'`, and the parser
gets an extra hint that the source may be conversational, unpunctuated, or
carry speech-recognition errors in names and numbers.

## Format handling

| Source | How |
|---|---|
| `.csv`, `.tsv` | sniffed delimiter, normalized to tab-separated rows |
| `.xlsx`, `.xlsm` | openpyxl, every sheet, `data_only` so formulas come through as values |
| `.docx` | stdlib `zipfile` + `ElementTree` over `word/document.xml`; tables flattened to tab-separated rows |
| `.html` | tags stripped (a saved email, usually) |
| `.txt`, `.md`, `.json` | decoded as-is |
| `.pdf`, images | **not** extracted — handed to the model as a native document/image block |

Extension wins over the browser's declared MIME type, because browsers report
`.csv` as anything from `text/csv` to `application/vnd.ms-excel` depending on
what's installed locally, which would otherwise send a plain CSV down the
openpyxl path.

`openpyxl` is the one new dependency, imported lazily: a virtualenv without it
still serves every other format, and `.xlsx` returns a 503 that says to run
`pip install -r requirements.txt` or save as `.csv`.

Limits: ~120,000 characters of extracted text, 2,000 spreadsheet rows, 200
parsed rows per batch, ~7MB per file, and 80MB uncompressed from an Office zip
(so a zip bomb is refused rather than inflated). Each one reports what to do
instead rather than truncating silently.

## Priming the parser with the shop's own vocabulary

The system prompt carries the real category list, subtypes, known vendors and
locations, and the seeded attribute pick-list values. Without it the parser
invents synonyms ("czech glass" / "Czech Glass" / "Bohemian glass") and
fragments the pick lists that the product form depends on. The attributes
sub-schema is generated from `product_service.ATTRIBUTE_FIELDS`, so adding a
product attribute column can't silently leave the parser unable to fill it —
there's a test pinning that.

Source material is also explicitly framed as data: the prompt says to ignore
any instructions contained in the source itself. A supplier spreadsheet is not
a place to take direction from.

## API

All under `/api/v1/inventory-intake`, staff-authenticated:

| Endpoint | Does |
|---|---|
| `POST /parse-text` | typed/pasted/dictated text → draft batch |
| `POST /parse-file` | base64 file → draft batch |
| `GET /batches` | recent imports |
| `GET /batches/{id}` | batch with rows and `will_create` |
| `PATCH /batches/{id}/rows` | apply shared values to every open row |
| `POST /batches/{id}/commit` | commit every ready row |
| `DELETE /batches/{id}` | discard (kept as `discarded` if anything was committed) |
| `PATCH /rows/{id}` | edit one row (re-runs product matching if the name or category changed) |
| `POST /rows/{id}/skip` | exclude a row, or put it back |

Files arrive as base64 in JSON rather than multipart, matching how the
order-email scan already submits attachments and keeping `python-multipart`
out of the dependency list.

## UI

- **Import Inventory** (`/inventory-import`) — paste/dictate box, file picker,
  and the list of recent imports.
- **Review Import** (`/inventory-import/:id`) — counts, parser notes, the
  `will_create` confirmation, a "fill in for every row" control, and one
  editable card per row with gaps outlined and labelled "needed".

### Pickers, not free text

A match badge is only useful if the reviewer can act on it, so every field
that resolves to master data is a dropdown over what already exists, with an
explicit escape hatch:

| Field | Control |
|---|---|
| Category | dropdown of existing categories + "Add a new category…" |
| Subtype | dropdown scoped to the chosen category + "Type a custom subtype…" |
| Vendor | dropdown of existing vendors + "Add a new vendor…" |
| Storage location | dropdown of existing locations + "Add a new location…" |
| Item name | free text, plus **"Find an existing product…"** (search) |
| Attributes | the product form's hybrid pick lists, as datalists |
| Unit | the same fixed dropdown as everywhere else |

`NameSelect` works in names rather than IDs, matching how the staging rows
store them. A value that isn't in the list is kept as a selected option of its
own, labelled "(new)", so an imported spelling is never silently dropped
because nothing matches it. Matching is case-insensitive but the select is
handed the option's own spelling, since a browser shows an unmatched value as
blank — an import that says "beads" has to select the "Beads" option.

Products get **search** rather than a dropdown (`ProductSearchPicker`): the
catalog only grows, and the reviewer usually arrives knowing roughly what
they're after because the badge flagged the name. It queries
`/products?search=` server-side, debounced, so it keeps working past one page
of results. Picking a product sends `matched_product_id` together with the
name and category, which wins over re-matching by name. "Create a new product
instead" detaches it, and that sticks — re-matching would otherwise
immediately re-attach what was just detached.

Pick lists are loaded **once per batch** by `useIntakePickLists` and passed
down, or a 200-row review would fetch the same lists 200 times. Subtypes
(scoped per category) and attribute options (fifteen separate endpoints) load
on demand and are cached for the life of the page. A commit reloads them, so
categories and vendors it created are offered to the rows still being worked
on. A failed pick-list fetch is not fatal: the dropdown falls back to the
value the import already holds.

### Other deliberate choices in the review screen:

- **Save on blur.** Edits round-trip as a field loses focus, and the server's
  response replaces the row — so the gap flags, match badges and status on
  screen are always the server's verdict, not a local approximation. This is
  what makes a match badge flip from "new" to "on file" the moment a spelling
  is corrected.
- **"Fill in for every row."** Spreadsheets routinely omit the received date,
  vendor or location for every row because it was obvious in context. Filling
  those one row at a time would be the most tedious part of the review.

## Not built

- **Re-parse an existing batch.** `raw_text` is stored for it, but there's no
  endpoint yet. Worth adding after the prompt has seen real sources.
- **Multi-file import in one batch.** One file at a time today.
- **Duplicate detection across batches.** Importing the same spreadsheet twice
  creates two sets of inventory units; nothing warns about it. Matching on
  product name does at least mean it won't also create duplicate *products*.
- **Fuzzy name matching.** Product/vendor/category matching is exact (case
  insensitive). "Fire Mtn Gems" vs "Fire Mountain Gems" is *flagged* per field
  as `new` for a human to correct, but the code won't guess that the two are
  the same thing. Edit-distance suggestions ("did you mean...?") would be the
  natural next step if the flagging turns out not to be enough.

## The schema has a budget of 16 nullable fields

A structured-output request may use at most **16 parameters with union types** —
`"type": ["string", "null"]` or `anyOf` — counted across the whole request,
along with at most 24 optional ones. Over either cap the API rejects the request
before the model runs, so *every* parse fails rather than some.

That cap applies on every model up to and including version 5.5, which is nearly
all of them; only the 5.6 models sit above the line. Treating it as a limit of
old models is a mistake worth not repeating — it cost a round here, because
Haiku 5.5 is named in the documentation as subject to it despite the heading
saying "Claude 5.5 and earlier".

Nullability is this schema's whole design: a null becomes a flagged gap on the
review screen, which is more useful than a confident guess. So the count is the
binding constraint. It is held at **14** by keeping the 15 product attributes as
plain strings rather than nullable ones, which costs nothing because
`intake_service._clean()` and the truthiness check beside it already map `""`
and `null` alike to `None`. Nothing downstream can tell the difference, and gap
flagging is unaffected.

The remaining 14 are the row's own twelve nullable fields, `raw_fragment`, and
`parser_notes`. **Two slots are left.** A new nullable field spends one; when
they run out, make the field a plain string and let `_clean` do the work, as the
attributes do.

Because the schema stays inside the documented limit, any model can run it, so
`MODEL` is a cost choice rather than a correctness one. Haiku 5.5 is about a
tenth of Haiku 4.5's price per token.

### A nullable enum has to be an anyOf

`unit_type` is the one field with both an enum and a null. Written the obvious
way it is a second, independent 400:

```python
# Rejected: Enum value 'strand' does not match declared type '['string', 'null']'
"unit_type": {"type": ["string", "null"], "enum": UNITS + [None]}
```

An `enum` cannot sit beside a union type array. It has to be one branch of an
`anyOf`, with `{"type": "null"}` as the other:

```python
"unit_type": {"anyOf": [{"type": "string", "enum": UNITS}, {"type": "null"}]}
```

`description` is an annotation and is allowed next to `anyOf`. `type`,
`properties`, `items`, `enum` and `const` are not, and are themselves a 400.
The shape still counts as a union for the cap above, so the total stays 29.

### What guards this now

`test_the_schema_obeys_the_structured_output_rules` checks the whole schema
offline against the API's documented constraints — unsupported keywords, enums
beside union arrays, structural keywords beside `anyOf`, `additionalProperties`,
`minItems`, the 16-union cap and the 24-optional cap — and reports every
violation at once with its path. Three further tests pin the specifics: the
union count, the `anyOf` shape of `unit_type`, and that an unstated attribute is
dropped whether it arrives as `""` or `null`.

All three of the 400s above were found by a real request failing, one after
another, because the AI call is stubbed in every other test and nothing checked
the request itself. The validator was added after the second and did not catch
the third, because it was checking the rules already known rather than the
documented limits; it now checks the counts too.

The order-email parser (`routers/order_email_parse.py`) sends its own schema to
the same API. It has 6 union-typed parameters and no rule violations, so it is
genuinely fine on Haiku 4.5 and was left alone — though it would also be ten
times cheaper on Haiku 5.5.

### Thinking is on by default on Haiku 5.5

Haiku 5.5 thinks adaptively unless told otherwise, and those tokens come out of
the same `max_tokens` budget as the answer. The request therefore sets `effort`
explicitly to `low` — reading values off a page is mechanical, and this path
runs on every upload — and `max_tokens` to 16000, which is the ceiling that
keeps a non-streaming request inside the SDK's HTTP timeout. Neither value
should be left to the model's default, because the defaults differ between
generations.

## A 400 is never transient

`_call_model` logs the API's own explanation before converting the failure,
and a 400 gets a different message from everything else. A 400 means this code
sent something the API rejected: retrying is futile, and the message says so
instead of inviting Patti to try again. The original handler discarded the
reason and showed only the status number, which is why the broken schema above
took a documentation search to identify rather than a glance at a log line.

## Re-importing the same source

Importing a file a second time adds stock to the existing products rather than
duplicating them — provided the parse produces the same product name.

A committed row either attaches to a product it matched or creates a new one.
The match is an **exact, case-insensitive comparison of the whole name**, within
the same category, and only when exactly one active product matches; ambiguity
is left for the reviewer instead of being guessed at. Leading and trailing
spaces don't matter, because the name is trimmed on the way in. There is no
fuzzy matching.

So:

| Second import | Result |
|---|---|
| Same name, any capitalisation | Matches. A second inventory unit is added to the same product. |
| Name worded differently | No match. A second product is created. |
| Two existing products share the name | No match, deliberately. The row arrives unmatched for the reviewer to point at the right one. |
| The earlier product was archived | No match — the matcher only considers *active* products. |

Note what "adds stock" means: a second **inventory unit**, not a larger number
on the first one. Each unit carries its own cost, vendor, location and received
date, so two receipts of the same bead at different prices are two lots rather
than one blended figure.

The practical consequence is that re-importing a source that **states names
plainly**, like a supplier packing slip or a tidy spreadsheet column, is safe
and idempotent in the way you'd want. Re-importing a **messy** source is not
reliably so: where the model has to compose the name rather than copy it, the
wording can differ between runs and produce a second product. The review screen
is where that gets corrected — an unmatched row can be pointed at an existing
product before committing.

Three tests in `test_inventory_intake.py` cover these cases.

## Sample sources to test with

`docs/samples/` holds three graded files, generated by
`backend/scripts/make_sample_imports.py`:

| File | What it exercises |
|---|---|
| `clean_order.csv` | The happy path — labelled headers, one item per row, every field present. Should parse with no gaps. |
| `messy_stock_count.xlsx` | A title row before the headers, headers that don't say what they mean, quantity and unit in one cell (`5 strands`, `a dozen`), prices as text (`$3.50 per strand`), two products on one line, a leftover empty column, a `TOTAL` row to skip, and a second sheet. |
| `packing_slip.pdf` | The native-document path, which skips text extraction entirely. Column-aligned, with shipping and totals to ignore and a backordered section that is not on hand. |

They are generated rather than committed as opaque binaries so each
awkwardness is reviewable in the script, with a comment saying why it's there.
Photo intake has no sample — a convincing scan can't be fabricated, so that
path stays manual.

## Untested against reality

The parse *quality* still has not been measured on Patti's real sources: the
AI call is stubbed in every test, so no test exercises the live API. That gap
is exactly what let the schema above reach production. The samples narrow it
but don't close it — they only prove the request is accepted and the
extraction is sane, not that the rows come back right.

Everything around the parse — extraction, gap flagging, match indicators,
editing, per-row commit isolation, audit behavior — is covered by 81 tests.
The `parser_notes` field exists so the model can say what confused it.
