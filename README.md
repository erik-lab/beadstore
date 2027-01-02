# Patti Back Office

Internal back-office web app for inventory, product, catalog, supplier order, and receiving
management. Not a customer-facing storefront. See `docs/design/mvp-technical-design.md` for the
approved technical design this implementation follows.

- **Backend**: FastAPI + SQLAlchemy + Alembic, in `backend/`
- **Frontend**: React + Vite + TypeScript, in `frontend/`
- **Database / Auth**: Supabase-hosted Postgres + Supabase Auth (email/password)

This file is the operational one — setup, troubleshooting, deployment. For how the system is
designed, why it is that way, and what Patti is trying to achieve, start at
[`docs/README.md`](docs/README.md). In particular, [`docs/decisions/`](docs/decisions/) records
what was rejected and why, which is the thing commit messages and design docs don't keep.

## Local Setup

> **Windows (Git Bash) users:** a venv's executables live in `.venv/Scripts/` on Windows, not
> `.venv/bin/` (that's the Linux/Mac layout) — swap `bin` for `Scripts` in every `./.venv/bin/...`
> command anywhere in this README, not just this section. If a command run through an *activated*
> venv (prompt shows `(.venv)`) still says "command not found," the package was never actually
> installed into it — run the `pip install` step again rather than assuming activation alone did
> something. See **Troubleshooting** below for the most common Windows pip failure (a certificate
> error).

This project runs on non-default ports — **8123** for the backend, **5193** for the frontend —
rather than FastAPI's/Vite's own defaults (8000/5173), to avoid clashing with other projects on the
same machine (see `docs/design/dev-cheat-sheet.md`). Both commands below already pass the right
`--port`; if you ever start either without it, you'll get the wrong default and every request from
the other side will fail with "Failed to fetch" (frontend pointed at a port nothing's listening on)
or a CORS error (backend not expecting that origin) — see **Troubleshooting**.

### 1. Backend

On **Windows**, substituting `Scripts` for `bin`:

```bash
cd backend
python -m venv .venv
./.venv/Scripts/pip install -r requirements.txt
cp .env.example .env   # edit values, see Environment Variables below
./.venv/Scripts/alembic upgrade head
./.venv/Scripts/python scripts/seed.py
./.venv/Scripts/python scripts/seed_attribute_picklists.py
./.venv/Scripts/uvicorn app.main:app --reload --port 8123
```

On **macOS / Linux**:

```bash
cd backend
python3 -m venv .venv
./.venv/bin/pip install -r requirements.txt
cp .env.example .env   # edit values, see Environment Variables below
./.venv/bin/alembic upgrade head
./.venv/bin/python scripts/seed.py
./.venv/bin/python scripts/seed_attribute_picklists.py
./.venv/bin/uvicorn app.main:app --reload --port 8123
```

Backend runs at `http://localhost:8123`. Health check: `GET /health`.

For quick local development without a Supabase Postgres instance, `DATABASE_URL` can be left as
the SQLite default in `.env.example` (`sqlite:///./beadstore_dev.db`) — SQLAlchemy models avoid
Postgres-only types so the same code runs against either. Use a real Supabase Postgres URL for
anything beyond local iteration.

### 2. Frontend

```bash
cd frontend
npm install
cp .env.example .env   # edit values, see Environment Variables below
npm run dev -- --port 5193
```

Frontend runs at `http://localhost:5193` and expects the backend at `VITE_API_BASE_URL`
(`http://localhost:8123/api/v1` — already the `.env.example` default).

### Restarting after a reboot

Nothing here needs redoing from scratch after a restart — the venv, `node_modules`, `.env` files,
and local SQLite DB all persist on disk. Just:

> **After pulling new commits**, install dependencies and run migrations first if either has
> changed. On Windows (PowerShell) the venv puts these in `Scripts/`, not `bin/`:
>
> ```powershell
> cd backend
> ./.venv/Scripts/pip install -r requirements.txt
> ./.venv/Scripts/alembic upgrade head
> ```
>
> On macOS/Linux use `./.venv/bin/` instead. The `cd backend` matters: `requirements.txt` and
> `alembic.ini` live there, not at the repo root, so running these from the root fails with
> "Could not open requirements file". Import Inventory, for instance, added both a
> dependency (`openpyxl`) and a migration — without the former, `.xlsx` uploads return a 503
> explaining it while every other format keeps working.

**Windows** (Git Bash or PowerShell) — the venv's executables are in `Scripts/`:

```bash
# backend
cd backend
./.venv/Scripts/uvicorn app.main:app --reload --port 8123

# frontend (separate terminal)
cd frontend
npm run dev -- --port 5193
```

**macOS / Linux** — same thing, but `bin/`:

```bash
# backend
cd backend
./.venv/bin/uvicorn app.main:app --reload --port 8123

# frontend (separate terminal)
cd frontend
npm run dev -- --port 5193
```

If a command errors with "command not found" / "No such file or directory," that means the venv
itself is missing or incomplete (e.g. it was deleted, or `pip install` never fully completed last
time) — rerun the full Backend setup above, starting from `pip install -r requirements.txt`. This
does not touch `.env` or the database, only the `.venv` folder's installed packages.

## Troubleshooting

**`pip install` fails with `SSL: CERTIFICATE_VERIFY_FAILED` / "unable to get local issuer
certificate"** — this is a local machine/network issue, not a repo problem. Almost always caused by
a corporate VPN, antivirus, or firewall product doing "HTTPS scanning" (Zscaler, Netskope, some
antivirus web-protection features) that intercepts the connection with its own certificate, which
Python's bundled trust store (`certifi`) doesn't know about.

**Fix it properly — upgrade pip.** pip 24.2 and newer verify against the OS certificate store (the
same one the browser trusts) by default, so this stops recurring on every dependency change. The
catch is that upgrading pip is itself a download, so a stale pip can't fetch its own replacement.
Break the cycle with the `truststore` package, which is already a dependency of this project and so
is already installed in the venv:

```bash
cd backend
pip install --use-feature=truststore --upgrade pip
pip --version          # confirm it actually moved
pip install -r requirements.txt
```

`--use-feature=truststore` exists from pip 22.2 on and imports `truststore` from the environment,
so it works even on the pip that `python -m venv` shipped with. After the upgrade, plain
`pip install` needs no flags.

> **Check the version number, don't trust the exit.** A pip too old to fetch anything reports its
> own failed self-upgrade as `WARNING: There was an error checking the latest version of pip` and
> exits 0 — it looks like it worked. Only `pip --version` tells you.

**Fastest unblock, if you just need this one install to go through:**

```bash
pip install --trusted-host pypi.org --trusted-host files.pythonhosted.org -r requirements.txt
```

This relaxes certificate checking for those two PyPI hosts, for that one install — it doesn't
change how the app itself talks to Supabase/Etsy/anything else. Note that pip resolves the whole
requirements file or none of it: a host failure on any single line aborts the run before the lines
below it are attempted, however optional their comments say they are.

**`CERTIFICATE_VERIFY_FAILED` from the app, not just pip** — something local is
intercepting HTTPS (corporate proxy, VPN, or antivirus HTTPS scanning) and presenting its own
certificate. It affects outbound calls to Supabase Storage, Anthropic and Etsy, not only `pip`.
`python -m scripts.check_storage` prints the full fix when it hits this. The simplest fix is
`USE_SYSTEM_TRUST_STORE=true` in `backend/.env`, which makes Python verify against the OS
certificate store — the same one the browser trusts — for every library at once. Certificates are
still verified; only the trust source changes. Leave it off on a server.

The narrower alternative is `STORAGE_S3_CA_BUNDLE` pointing at a PEM of your machine's roots,
which covers object storage only. Note that `.env` is read by pydantic-settings into its own
object and never exported to `os.environ`, so library-standard names like `AWS_CA_BUNDLE` or
`SSL_CERT_FILE` placed there are silently ignored — they would have to be real machine environment
variables. That is why both of these are explicit app settings instead. Never
disable certificate verification — that setting would follow the code into production, where the
interception doesn't exist and the risk is real. A deployed server normally doesn't see this at
all, so it blocks local testing rather than deploying.

**`./.venv/bin/<something>: No such file or directory` on Windows** — the venv layout is
`.venv/Scripts/` on Windows, not `.venv/bin/`. Use `./.venv/Scripts/alembic`,
`./.venv/Scripts/python`, `./.venv/Scripts/uvicorn`, etc. instead. If the venv is *activated*
(prompt shows `(.venv)`) you can also drop the path entirely and just run `alembic`, `python`,
`uvicorn` — activation puts `Scripts/` on `PATH` for you.

**A previously-activated venv's commands aren't found even though `(.venv)` shows in the
prompt** — activation succeeded but the package itself was never installed (or the venv predates
`requirements.txt` gaining a new dependency). Run `pip install -r requirements.txt` again; it's
safe to re-run and only installs what's missing/outdated.

## Environment Variables

### Backend (`backend/.env`)

| Variable | Purpose |
|---|---|
| `ENV` | `local` / `staging` / `production` |
| `DATABASE_URL` | App DB connection (pooled connection when using Supabase) |
| `DATABASE_URL_MIGRATIONS` | Direct (non-pooled) DB connection for Alembic; falls back to `DATABASE_URL` if unset |
| `SUPABASE_URL` | Supabase project URL |
| `SUPABASE_JWT_SECRET` | Used to verify Supabase-issued JWTs (Project Settings → API → JWT Secret) |
| `SUPABASE_JWT_AUDIENCE` | Expected JWT audience, normally `authenticated` |
| `ALLOWED_USER_EMAILS` | Comma-separated addresses allowed to sign in for the first time. Required — an empty value admits nobody new |
| `ALLOW_PUBLIC_SIGNUP` | `true` lets any Supabase account in the project straight in. Development only; keep `false` |
| `REQUIRE_MFA` | `true` refuses any session that hasn't verified a second factor. Leave `false` until everyone has enrolled — see below |
| `CORS_ORIGINS` | Comma-separated allowed frontend origins, e.g. `http://localhost:5193` for local dev |

### Frontend (`frontend/.env`)

| Variable | Purpose |
|---|---|
| `VITE_API_BASE_URL` | Backend API base URL — `http://localhost:8123/api/v1` for local dev |
| `VITE_SUPABASE_URL` | Supabase project URL |
| `VITE_SUPABASE_ANON_KEY` | Supabase anon/public key (safe to expose to the browser) |

Neither `.env` file should ever contain a Supabase **service role** key — the frontend only uses
the anon key for the Auth SDK, and all data access goes through the FastAPI backend rather than
direct browser-to-database calls.

## Supabase Setup

1. Create a Supabase project (Erik).
2. In **Authentication → Sign In / Providers**, keep Email enabled and turn **"Allow new users
   to sign up" OFF**. This matters more than it looks: a Supabase account in this project is
   what the back office authenticates against, so with that toggle on, anyone who signs up
   could reach the whole inventory. It ships **on** by default.
3. Set `ALLOWED_USER_EMAILS` in `backend/.env` (and in Render) to the addresses allowed to sign
   in. This is the second lock — the app refuses a first-time sign-in from any other address
   even if the Supabase toggle is wrong. Someone who already has a profile is never locked out
   by it, so a typo here is recoverable.
4. Create one Supabase Auth user per person (Patti and Erik), each with their own email/password —
   no shared credentials. This can be done from the Supabase dashboard under
   **Authentication → Users → Add user**. Their addresses must also appear in
   `ALLOWED_USER_EMAILS`.
5. In **Authentication → Multi-Factor Authentication**, confirm **App Authenticator (TOTP)**
   is enabled. It is on by default. SMS is Pro-plan only and isn't used — see
   [ADR-0027](docs/decisions/0027-a-password-is-one-lock-not-two.md).
6. Copy the project URL and anon key into `frontend/.env`.
7. Copy the project URL and JWT secret (**Project Settings → API → JWT Secret**) into
   `backend/.env`.
8. Copy the Postgres connection string (**Project Settings → Database**) into
   `backend/.env` as `DATABASE_URL` (pooled/session mode) and `DATABASE_URL_MIGRATIONS`
   (direct connection, used only for running Alembic).

## Turning on two-step sign-in

A password alone is one lock. The allowlist decides *who* may sign in; it does nothing
about a stolen password belonging to someone on it. Behind this login are supplier
invoices, cost prices, a connected mailbox, and the ability to delete products outright.

**Do this in order.** Turning enforcement on before everyone has enrolled locks out
whoever hasn't — including whoever would have to turn it back off.

1. Deploy with `REQUIRE_MFA=false` (the default).
2. Each person signs in, opens **Settings → Two-step sign-in**, and presses **Set up**.
   Scan the QR code with an authenticator app — Google Authenticator, Microsoft
   Authenticator, 1Password and Authy all work — then type the 6-digit code to confirm.
   Nothing is in force until that code is accepted.
3. Check both accounts show **On** under Settings.
4. Set `REQUIRE_MFA=true` in Render and redeploy.

After that, signing in asks for a code before the app loads. `/auth/me` deliberately
stays reachable without a code, so the enrolment screen can never lock itself away;
every other endpoint refuses a password-only session with a 403.

To remove a factor, use **Remove** in the same section — it takes effect immediately,
and with `REQUIRE_MFA=true` that account can't get back in until it enrols again.

### If someone loses their phone

They can't fix this themselves, and Supabase issues no recovery codes for project
users — so this is the only way back in:

```bash
cd backend
SUPABASE_SERVICE_ROLE_KEY=... ./.venv/bin/python scripts/clear_mfa_factor.py patti@example.com
```

The key comes from Supabase (**Project Settings → API → service_role**) and is passed
for that one run only. Don't put it in `backend/.env` and don't add it to Render —
nothing that runs unattended should be able to strip someone's second factor. The
script lists what it's about to remove and makes you type `yes`.

Confirm who you're actually talking to first. The script can't, and "I'm locked out"
is the easiest story in the world to tell. See
[ADR-0028](docs/decisions/0028-break-glass-for-a-lost-authenticator.md).

Worth rehearsing once, before you need it: enrol a spare factor, clear it with the
script, enrol again.

## Migrations

```bash
cd backend
./.venv/bin/alembic upgrade head          # apply migrations
./.venv/bin/alembic revision --autogenerate -m "describe change"   # generate a new migration after model changes
```

## Seed Data

```bash
cd backend
./.venv/bin/python scripts/seed.py
./.venv/bin/python scripts/seed_attribute_picklists.py
```

`seed.py` seeds: product categories (Beads, Findings) with example subtypes, a system "Unknown
Vendor" record (used when a supplier order's vendor isn't known), one demo vendor, one demo
location, and one demo product with an inventory unit.

`check_storage.py` (`python -m scripts.check_storage`) is not seed data — it
round-trips a test file through the configured object storage and reports what
it resolved, for diagnosing a failing photo upload.

`seed_attribute_picklists.py` seeds ~350 pick-list values (material, color, size, shape, finish,
manufacturing method, design motif, hole configuration, cut style) and additional
categories/subtypes, sourced from a taxonomy survey of other bead stores — so pick-list dropdowns
have useful suggestions before real inventory exists.

Both are safe to re-run — idempotent.

## Tests

### Backend

```bash
cd backend
./.venv/bin/python -m pytest -q
```

400 tests covering: auth (including the profile-auto-provisioning race condition), product CRUD
and validation, inventory unit CRUD and adjustments, purchase order creation and line validation,
receiving against an existing order (full match, shortage, overage, damaged, substitution,
unresolved, multiple receipts against the same line reconciling cumulatively), retroactive
receiving with no prior order, required-field/numeric-bounds validation across the API, the audit
log's automatic create/update/delete capture, sales recording (FIFO inventory consumption,
insufficient-stock rejection), the storefront-facing API (auth scoping, published-only visibility,
price-tampering resistance), and the Etsy integration (OAuth/PKCE handshake, push/pull sync,
webhook signature verification) driven against the built-in Etsy simulator rather than mocked, and
product codes (check-character validation, uniqueness, immutability), product images (the storage
adapter driven for real against local storage, EXIF/GPS stripping, orientation, resizing, ordering
and duplicate detection), the Mold Designer (the engine driven for real on synthetic terrain
with no network, the elevation-cache filename pinned to what the engine looks for, the settings
contract, the greyed-out-field rules, and the design lifecycle through to both print qualities),
and
inventory intake (text extraction from CSV/XLSX/DOCX/HTML, missing-field flagging, row editing and
bulk fill, per-field new-vs-existing match indicators, per-row commit isolation, existing-product
matching and re-matching after a correction, and keeping staging churn out of
the audit log) with the AI parse itself stubbed.

### Frontend

```bash
cd frontend
npx tsc -b        # typecheck
npm run build     # production build
```

There is no automated frontend test suite in this MVP (see Known Limitations). Manual
verification steps are listed below and were exercised against a live backend + browser during
development.

## Deployment (Render)

One Render **Web Service**, combining both halves: the backend build step also builds the
frontend, and FastAPI serves the built frontend directly (static assets + a client-side-routing
fallback) alongside the `/api/v1/*` endpoints. See `docs/design/render-deployment-guide.md` for
the exact build/start commands, every environment variable, Supabase-side notes, and the tradeoffs
of this single-service approach vs. running the frontend as its own service. Never commit real
secrets to the repo — configure them in the Render dashboard.

## Installable App (PWA)

The frontend ships a minimal web app manifest (`frontend/public/manifest.webmanifest`) and a
static-shell-only service worker (`frontend/public/sw.js`), so once deployed on Render over HTTPS
it can be installed from the browser on a laptop/desktop or added to a phone's home screen. The
service worker only caches the app's own HTML/JS/CSS/icons — it never caches API responses, so no
inventory/product/vendor/order/receipt data is ever stored on the device. There is no offline
support for actual business workflows; installing only changes how the app opens (its own window/
icon instead of a browser tab). See `docs/design/pwa-install-instructions.md` for install/
uninstall steps to share with Patti and Erik.

**Cache versioning:** `npm run build` automatically stamps a fresh, unique cache-version string
into the built `dist/sw.js` (`scripts/stamp-sw-version.mjs`) — the source `public/sw.js` keeps a
placeholder and is never hand-edited per release. The service worker's `activate` handler deletes
any cache that doesn't match the current build's version, so every deploy automatically cleans up
the previous one; nobody has to remember to bump a version number by hand. The backend also
explicitly serves `/sw.js`, `/index.html`, and `/manifest.webmanifest` with
`Cache-Control: no-cache` (see `app/main.py`), so neither the browser nor any intermediary can
serve a stale copy of those specific files regardless of the service worker logic — hashed asset
files under `/assets/` are safe to cache long-term instead, since their filename changes whenever
their content does. The cache-cleanup behavior was verified by simulating two consecutive builds
served from the same URL (mimicking a redeploy): the first build's cache populated as expected,
and after swapping in the second build and forcing an update check, the old cache was fully
deleted and only the new build's cache remained.

## Manual Acceptance Checklist

Run through this after `docker`-free local setup (or against a deployed environment) with a real
Supabase project:

- [ ] Log in with a Patti/Erik Supabase account; confirm an unauthenticated visit to any route
      redirects to `/login`.
- [ ] Log out; confirm protected pages are no longer reachable.
- [ ] Create a vendor.
- [ ] Create a product (Beads or Findings category), leaving optional attributes blank.
- [ ] View the product detail page; confirm inventory/catalog sections show correctly when empty.
- [ ] Create a catalog listing for that product.
- [ ] Create an inventory unit directly (manual stock entry) for the product.
- [ ] Create a location and assign it on an inventory unit.
- [ ] Create a supplier order for the vendor with one product-linked line and one free-text line.
- [ ] Mark the order "Ordered".
- [ ] Receive against the order with a short quantity on one line; confirm the order shows
      "Partially Received" and the discrepancy appears under Receiving Discrepancies.
- [ ] Receive the remainder; confirm the order reaches "Received".
- [ ] Use "Receive without prior order"; confirm a retroactive supplier order and receipt appear
      under Supplier Orders, marked as created during receiving.
- [ ] Confirm the free-text/unresolved item from the previous step shows under "Items Needing
      Product Match", then match it to a product and confirm it drops off the list.
- [ ] Check the Dashboard counts reflect the above changes.

## Deleting products in bulk

The product list has a checkbox per row, a select-all in the header, and a
`Delete` action that appears once something is selected. It exists so a round
of test imports can be cleared out without archiving each product one at a
time.

**Delete is not archive.** Archiving keeps the product and hides it; this
removes it, along with its own inventory units and photos (including the files
in object storage). Intake history survives — the batch rows that referenced
the product have their link nulled rather than being deleted with it.

A product held by business history is **kept, not deleted**: a sale, a finished
piece, a catalog listing, a purchase order line or a receipt line all block it,
and the reason comes back naming which. That is reported per product, so
selecting a dozen rows and finding one of them is on an order deletes the other
eleven and tells you why the twelfth stayed. Archiving remains the way to retire
something with history behind it.

Worth knowing alongside the intake matcher: it only considers *active* products,
so an archived leftover will not absorb a re-import of the same item — it
quietly becomes a second product. Deleting test data avoids that; archiving it
does not.

## Known Limitations

- No automated frontend test suite (component/E2E) — see Deferred Follow-ups below.
- Inventory unit and receiving-discrepancy list rows show "Linked product" rather than the
  product's name (the API returns product IDs; resolving names client-side was deferred to keep
  the MVP list endpoints simple — see Recommended Next Fixes).
- Frontend TypeScript types are hand-written to mirror the backend Pydantic schemas rather than
  generated from the OpenAPI spec (noted as a recommendation in the design doc; not done in this
  pass).
- No pagination controls in the UI yet, though list endpoints support `limit`/`offset`.
- Product photos have storage, an API and an upload UI (see
  `docs/design/product-images.md`), but **nothing pushes them to Etsy yet** — that needs
  `uploadListingImage` and `updateListing(state=active)` — both now implemented and driven against
  the simulator. The older `image_url` / `image_status` / `media_notes` columns on `products` are
  superseded by the `product_images` table and remain unused.
- The Mold Designer turns a place into a 3D-printable topographic piece and casting mold (see
  `docs/design/mold-designer.md`). Saved designs store the recipe — resolved area plus settings —
  and the STLs are regenerated on download, so a design costs ~100KB instead of 8-80MB and the
  print quality (FDM 0.2mm or resin 0.1mm) is chosen per download rather than fixed at save time.
  Engine runs hold a lock: a 50mm round piece at 0.1mm peaks at 266MB, measured, and the app
  shares one small instance. Uploading your own GeoTIFF is the one engine input not exposed —
  it's the only thing that would need rasterio, which installs 118MB of GDAL.
- Activating an Etsy listing is deliberately a separate action from pushing one, and never
  automatic: going active is what Etsy's per-listing fee pays for, so a price or stock sync must
  not be able to trigger it. Pushed listings stay drafts until someone presses Activate.
- `updateListing`'s `state` parameter is implemented from Etsy's documented listing states but was
  never confirmed as settable through that call by any published source — if activation fails
  against the real API, check that first.
- A deployed environment (Render) **must** set `STORAGE_BACKEND=s3`, not just the
  `STORAGE_S3_*` values. The default is `local`, and local storage on a platform with a
  disposable filesystem accepts uploads, serves them back, and loses every file on the next
  deploy — with no symptom until then. The app now refuses local storage when it detects a
  deployed host rather than allowing that silently.
- The Supabase Storage backend has been verified against a real bucket with
  `python -m scripts.check_storage`. The automated tests still drive local-filesystem storage
  only, since CI has no Supabase to reach; what's covered for S3 is the wiring, not a live call.
- `lot` remains a valid backend unit type for internal costing use but is intentionally excluded
  from the UI's unit-type dropdown. Import Inventory's AI parser is held to the same list, so it
  can't propose a unit the review screen couldn't show selected.
- Import Inventory's dictation uses the browser's own speech recognition, which Chrome, Edge and
  Safari have and **Firefox does not**. The page detects this and points at the text box instead.
- Import Inventory requires `ANTHROPIC_API_KEY`; unlike Order Email Scan there's no
  pattern-matching fallback, because the sources are arbitrary. Without a key the page returns a
  503 that says so.
- Import Inventory's parse *quality* has not been measured against Patti's real spreadsheets and
  invoices — the AI call is stubbed in tests. Everything around the parse is covered; the prompt
  itself will need tuning once real sources come through.

## Deferred Features (per approved design)

Customer-facing storefront, customer orders, payment processing, shipping workflow, image
upload/media management, barcode scanning/generation, complex accounting/tax handling,
multi-warehouse fulfillment, and role-based permissions beyond authenticated access.

Two items from this list have since been built, at Patti's request, and are no longer deferred:
AI extraction/OCR and automated vendor import — see Order Email Scan (`Record Order`) and Import
Inventory (`docs/design/inventory-intake.md`).
