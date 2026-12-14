# Beadstore Dev Cheat-Sheet

Quick reference for this project specifically — ports are set non-default here to avoid
collisions with your other projects running at the same time.

> **On Windows, swap `bin` for `Scripts`** in every `./.venv/bin/...` below — the venv layout is
> `.venv/Scripts/` there, not `.venv/bin/`. So `./.venv/Scripts/uvicorn`,
> `./.venv/Scripts/pip`, `./.venv/Scripts/python`. A path with `bin` fails with
> "is not recognized as the name of a cmdlet" in PowerShell, or "No such file or directory" in
> Git Bash.

## After pulling new commits

```bash
cd backend
./.venv/bin/pip install -r requirements.txt   # only if requirements.txt changed
./.venv/bin/alembic upgrade head              # only if a new migration landed
```

Skipping these is the usual cause of an import error or a "relation does not exist" right after
a pull.

If pip dies with `SSL: CERTIFICATE_VERIFY_FAILED` / "unable to get local issuer certificate",
that's local HTTPS interception, not a broken venv. The durable fix is a current pip, which trusts
the OS certificate store; `truststore` is already installed, so it can bootstrap the upgrade:

```bash
pip install --use-feature=truststore --upgrade pip
pip --version          # a pip too old to fetch reports its own failure as a WARNING and exits 0
```

To bypass verification for just one install instead:

```bash
pip install --trusted-host pypi.org --trusted-host files.pythonhosted.org -r requirements.txt
```

Several dependencies are imported lazily and degrade to a 503 naming the missing package rather
than breaking startup: `openpyxl` (.xlsx intake), `pillow-heif` (HEIC photos), `boto3` (S3 storage),
`numpy`/`tifffile` (Mold Designer). That buys nothing during install, though — pip resolves the
whole requirements file or none of it, so one unreachable line aborts the lines below it.

## Ports (this project)

| Service | Port | Default (unused here) |
|---|---|---|
| Backend (uvicorn) | **8123** | 8000 |
| Frontend (Vite)   | **5193** | 5173 |

## Check object storage

```bash
cd backend
./.venv/bin/python -m scripts.check_storage
```

Round-trips a test file through whatever `STORAGE_BACKEND` points at and
cleans up after itself — no auth, no product, no browser. When a photo upload
fails, run this first: it says whether the problem is the storage config or
everything else. Works in the Render shell too, as a post-deploy smoke check.

## Start servers

```bash
# backend
cd backend
./.venv/bin/uvicorn app.main:app --reload --port 8123

# frontend
cd frontend
npm run dev -- --port 5193
```

Frontend's `VITE_API_BASE_URL` in `frontend/.env` needs to point at
`http://localhost:8123/api/v1` for the two to talk to each other locally.

## Stop a stray process on a port

```bash
lsof -i :8123          # find it
kill -TERM <pid>        # graceful
# or by name
pkill -f uvicorn
pkill -f gunicorn
```

## Common commands

```bash
# run tests
cd backend && ./.venv/bin/python -m pytest -q

# frontend build/typecheck gate
cd frontend && npm run build

# apply DB migrations
cd backend && ./.venv/bin/python -m alembic upgrade head

# seed reference/demo data (idempotent)
cd backend && ./.venv/bin/python -m scripts.seed
cd backend && ./.venv/bin/python -m scripts.seed_attribute_picklists
```

## Etsy integration (local, no real Etsy account needed)

Set `ETSY_SIMULATOR_ENABLED=true` in `backend/.env` (see `.env.example`) to turn on the built-in
fake Etsy server at `/etsy-simulator`, and `ETSY_API_BASE_URL` to point at it
(`http://localhost:8123/etsy-simulator` for this project's port). Then Utilities → Etsy
Integration works end-to-end — connect, push a listing, pull orders — against the simulator
instead of the real Etsy API. Switch `ETSY_API_BASE_URL` to `https://openapi.etsy.com/v3` and
turn the simulator off once there's a real Etsy Developer Portal app and shop to connect to.

## Deploy branch

Working branch: `claude/new-app-development-plan-njjwt7`

```bash
git push -u origin claude/new-app-development-plan-njjwt7
```

Render auto-runs `alembic upgrade head` on deploy (see start command in
`docs/design/render-deployment-guide.md`). One-off scripts (like the picklist
seed) still need to be run manually against prod after a deploy — see that
doc's "Render" section for how.

## Where things live

- Deployment details (Render settings, env vars, Supabase notes): `docs/design/render-deployment-guide.md`
- Architecture/schema notes: `docs/design/mvp-technical-design.md`
- This file: update it whenever ports/commands change so it doesn't go stale.
