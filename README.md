# CERTPortal — DFIR Portal

Portal for the DFIR team: incidents and their workflow, weighted hours against each case budget, the yearly
team planning, clients and contacts, and read-only links to RTIR, DFIR-IRIS and Velociraptor.

| Part | Stack |
| --- | --- |
| `web/` | Vue 3, Vite, TypeScript, Pinia, vue-router. Thales web palette, IBM Plex Sans / Mono (self-hosted) |
| `api/` | FastAPI, SQLAlchemy 2, Alembic, PostgreSQL 16. LDAP sign-in plus a break-glass account |
| `deploy/` | Docker Compose: `db`, `api`, `worker` (tool synchronisation), `web` (nginx) |

Documents (French):

- [Cahier des charges](docs/cahier-des-charges.md): the validated specification.
- [Guide d'exploitation](docs/exploitation.md): installation, configuration, backups, break-glass procedure and
  acceptance of the tool connections.

## Run in development

Needs PostgreSQL with a `certportal` role, a `certportal_dev` database and a `certportal_test` database for the tests.

```bash
cd api
python -m venv .venv && .venv/bin/pip install -r requirements.lock -e '.[dev]'
export CERTPORTAL_ENV=development CERTPORTAL_COOKIE_SECURE=false \
  CERTPORTAL_DATABASE_URL=postgresql+psycopg://certportal:certportal@localhost:5432/certportal_dev \
  CERTPORTAL_SECRET_KEY=$(.venv/bin/python -m app.cli generate-key)
.venv/bin/alembic upgrade head
.venv/bin/python -m app.cli seed-demo                    # optional sample data, empty database only
.venv/bin/python -m app.cli break-glass set-password     # sign in without a directory
.venv/bin/uvicorn app.main:app --port 8000
```

```bash
cd web
npm ci
npm run dev        # http://localhost:5173, proxies /api to port 8000
```

## Tests

```bash
cd api && .venv/bin/pytest
cd web && npm test && npm run build
```

Tool clients are tested against recorded-shape responses (RT REST2, IRIS 2.4, Velociraptor VQL rows); run the
acceptance steps of the operations guide against the real servers.

## Structure

| Path | What lives there |
| --- | --- |
| `api/app/routers/` | One module per resource: auth, members, clients, cases, time entries, overview, planning, integrations, audit |
| `api/app/services/` | Weighting of hours, French holidays, encryption, audit, tool clients (`integrations/`) |
| `api/app/auth/` | LDAP and break-glass authentication |
| `api/migrations/` | Alembic migrations |
| `web/src/views/` | One component per route |
| `web/src/components/` | `layout/` shell, `ui/` shared primitives, feature folders (`case/`, `planning/`, `admin/`, …) |
| `web/src/services/` | Typed API client (`api.ts`) over a fetch wrapper with CSRF handling (`http.ts`) |
| `web/src/stores/` | Pinia stores: session and loaded portal data |
| `web/src/domain/` | Pure helpers: statuses, formatting, planning calendar, palette |
