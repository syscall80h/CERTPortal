# CERTPortal — DFIR Portal

Portal for the DFIR team: incidents and their workflow, weighted hours against each case budget, the yearly
team planning, clients and contacts, and read-only links to RTIR, DFIR-IRIS and Velociraptor.

| Part | Stack |
| --- | --- |
| `web/` | Vue 3, Vite, TypeScript, Pinia, vue-router. Thales web palette, IBM Plex Sans / Mono (self-hosted) |
| `api/` | FastAPI, SQLAlchemy 2, Alembic, PostgreSQL 16. LDAP sign-in plus a break-glass account |
| `deploy/` | Docker Compose: `db`, `api`, `worker` (tool synchronisation), `web` (nginx, HTTPS), `backup` (daily dumps) |
| `certportal` | Installation and administration script: `./certportal help` |

Documents (French):

- [Cahier des charges](docs/cahier-des-charges.md): the validated specification.
- [Guide d'exploitation](docs/exploitation.md): installation, commands, certificates, backups, updates, break-glass
  procedure and acceptance of the tool connections.

## Install on a server

Needs Docker Engine with the Compose plugin and git.

```bash
./certportal setup     # generates deploy/.env and a self-signed certificate, builds, starts
./certportal status
./certportal help      # every administration command
```

Then configure the directory in `deploy/.env`, install the organisation's certificate
(`./certportal cert install <crt> <key>`) and follow the operations guide.

## Develop

Everything runs in Docker with the source mounted; the API and the front reload on save.

```bash
./certportal dev up            # front http://localhost:5173, API http://localhost:8000/api/docs
./certportal dev break-glass   # password to sign in
./certportal dev seed          # demo data
./certportal dev test          # pytest, vitest, type check and build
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
