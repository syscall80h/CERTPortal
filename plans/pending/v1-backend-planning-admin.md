# v1 — Backend, authentication, people, planning, admin, integrations

Spec: [docs/cahier-des-charges.md](../../docs/cahier-des-charges.md) — validated 12/12/2026.

Repository layout after this plan:

```
api/            FastAPI app (Python 3.13), Alembic migrations, pytest suite
web/            current Vue front (moved from the repo root in Phase 0)
deploy/         docker-compose.yml, nginx.conf, .env.example
docs/           spec, operations guide (install, backup, break-glass)
```

## Phases

### Phase 0: Repository split and API skeleton
Verified when: `pytest` runs against a throwaway PostgreSQL, `npm run build` in `web/` is green, `docker compose config` validates.

#### Step 0.1: Move the front to `web/`, add `api/` skeleton (Size: S)
- Acceptance: front builds from `web/`; `GET /api/health` returns 200 with DB check; settings from env (`pydantic-settings`).
- Verification: `cd web && npm run build && npm test`; `cd api && pytest`
- Files: `web/**` (move), `api/pyproject.toml`, `api/app/{main,config,db}.py`, `api/tests/conftest.py`
- Test seams: HTTP via FastAPI `TestClient`, real PostgreSQL started by the test fixture
- Blocked by: spec validation

#### Step 0.2: Docker Compose and nginx (Size: S)
- Acceptance: `db`, `api`, `web` services; nginx serves the front and proxies `/api`; `.env.example` lists every variable.
- Verification: `docker compose -f deploy/docker-compose.yml config` (full `up` verified by the user; no Docker daemon in the build environment)
- Files: `deploy/*`, `api/Dockerfile`, `web/Dockerfile`
- Blocked by: 0.1

### Phase 1: Authentication (highest risk first)
Verified when: break-glass and LDAP login, logout, expiry, lockout and role checks pass in pytest; the front redirects to `/login` when signed out.

#### Step 1.1: Users, sessions, break-glass CLI and login (Size: M)
- Acceptance: `certportal break-glass set-password` (≥20 chars, Argon2id); login/logout/me endpoints; server-side sessions, CSRF; 5-failure lockout; every attempt audited.
- Verification: `pytest api/tests/test_auth_break_glass.py`
- Files: `api/app/auth/*`, `api/app/models/{user,session,audit}.py`, `api/app/cli.py`, migration
- Blocked by: 0.1

#### Step 1.2: LDAP login and group → role mapping (Size: M)
- Acceptance: service-account search + user bind over LDAPS/StartTLS; user created on first login; role recomputed each login; no recognised group → refused.
- Verification: `pytest api/tests/test_auth_ldap.py` (ldap3 `MOCK_SYNC` directory)
- Files: `api/app/auth/ldap.py`, config
- Blocked by: 1.1

#### Step 1.3: Front login, session guard, role-aware UI, break-glass banner (Size: M)
- Acceptance: `/login` (LDAP + "Emergency access" link); router guard; HTTP client with CSRF; actions hidden/disabled by role; red banner for break-glass sessions; logout.
- Verification: `npm test` (guard + client unit tests), Playwright screenshots of login and banner
- Files: `web/src/views/LoginView.vue`, `web/src/services/http.ts`, `web/src/stores/session.ts`, router, sidebar
- Blocked by: 1.1

### Phase 2: People and cases on the real API
Verified when: the front runs on the API with no mock left; permission matrix (§3 of the spec) covered by API tests.

#### Step 2.1: Team members, clients, client contacts (Size: M)
- Acceptance: CRUD per role; deactivation hides from assignment lists and closes sessions.
- Verification: `pytest api/tests/test_people.py`
- Blocked by: 1.2

#### Step 2.2: Cases, assignments, activity log (Size: M)
- Acceptance: create/edit case, status/step changes, lead + analysts with case roles, linked contacts and PM, activity entries on every change; analysts limited to their cases.
- Verification: `pytest api/tests/test_cases.py`
- Blocked by: 2.1

#### Step 2.3: Time entries with weighting and hour totals (Size: M)
- Acceptance: entries as start/end ranges (may cross midnight); weighted hours per spec §6.2 (x1.2 18–21h, x1.5 21–8h, x2 Sundays and French holidays, highest wins); pool consumption uses weighted hours; "My hours" screen.
- Verification: `pytest api/tests/test_time_entries.py`
- Blocked by: 2.2

#### Step 2.4: Front on the API (Size: M)
- Acceptance: `PortalService` implemented over HTTP; people screens (team, clients, contacts); assignment drawer; out-of-scope actions disabled "Coming soon"; mock kept only as dev seed.
- Verification: `npm test`, `npm run build`, Playwright walkthrough against a seeded API
- Blocked by: 2.2, 1.3

### Phase 3: Planning
Verified when: a lead can fill a range, an analyst only their own column with tentative tasks, colours follow type + status, holidays are locked.

#### Step 3.1: Task types and planning API (Size: M)
- Acceptance: task-type CRUD (admin) with default seed; one task per (member, day) enforced by a unique constraint; bulk set/clear over a range; French holidays computed; permission rules of spec §3.
- Verification: `pytest api/tests/test_planning.py`
- Blocked by: 2.1

#### Step 3.2: Planning grid (Size: L → split)
- 3.2a Grid rendering: virtualised weekday rows for a year, frozen date column and header, week separators, today row, legend, year switch (Size: M)
- 3.2b Editing: cell and range selection (mouse + keyboard), type picker, tentative/confirmed, note, clear (Size: M)
- Verification: `npm test` (selection and colour logic), Playwright screenshots (full year scroll, range edit)
- Blocked by: 3.1, 1.3

#### Step 3.3: Weekly rotation from planning (Size: S)
- Acceptance: overview "Team" panel and team page derived from on-call / coordination / triage tasks of the current week.
- Blocked by: 3.1

### Phase 4: Admin and integrations
Verified when: connections are stored encrypted, never returned, testable; sync jobs populate links and collector status from simulated tool responses.

#### Step 4.1: Encrypted connection store and admin screens (Size: M)
- Acceptance: connection CRUD per tool type; secrets encrypted (Fernet, key from env), write-only in the API; "Test" endpoint; admin UI for connections, task types, incident types, members, audit log.
- Verification: `pytest api/tests/test_connections.py` (asserts secrets never appear in responses or logs)
- Blocked by: 1.1

#### Step 4.2: DFIR-IRIS and RTIR read clients + import (Size: M)
- Acceptance: test connection, list cases/tickets, periodic sync (5 min) + manual, "Import from IRIS/RTIR" creating a pre-filled case, link status shown on the case; RTIR classification values cached as incident types.
- Verification: `pytest api/tests/test_iris.py api/tests/test_rtir.py` (HTTP mocked with recorded payload shapes)
- Blocked by: 4.1, 2.2

#### Step 4.3: Velociraptor status (Size: S)
- Acceptance: gRPC client from uploaded `api.config.yaml`; server reachability, version, client counts; sidebar card and case banner from real status.
- Verification: `pytest api/tests/test_velociraptor.py` (client mocked)
- Blocked by: 4.1

### Phase 5: Hardening and handover
- Operations guide (install, env, backups, key backup, break-glass procedure, integration test procedure for the user's real servers).
- Verification: full `pytest`, `npm test`, `npm run build`, Playwright pass over every screen.

## Decision log
| Decision | Chosen option | Why |
| --- | --- | --- |
| Backend | FastAPI + PostgreSQL | Official Python clients for Velociraptor (gRPC) and LDAP; user choice 12/12 |
| Integrations v1 | Config + test + read sync | User choice; no writes to source tools |
| Source of truth for cases | CERTPortal, linked to IRIS/RTIR ids | User choice |
| Break-glass | Local account, password only, CLI-managed, audited, lockout | User choice (no TOTP) |
| Roles | Admin / Lead / Analyst / Read-only from LDAP groups | User choice |
| Planning cell | One task per member per day; types configurable; no case link | User choice |
| Hours | Start/end ranges, weighted minute by minute, highest coefficient wins | User rules 12/12; stacking and Saturday assumed |
| Incident types | Read from RTIR classification field | User choice |
| Initial data | Empty database; demo seed in dev only | User choice |
| IRIS / RTIR clients | Plain `httpx` against their REST APIs | `dfir-iris-client` last released 2024; thin HTTP client is easier to keep current |
| LDAP library | `ldap3` | Pure Python, built-in mock for tests; last release 2021 but stable — revisit if it breaks on new Python |
| Secrets at rest | Fernet with key from `CERTPORTAL_SECRET_KEY` | Simple, audited primitive; key kept out of the DB |
| Repo layout | `web/` + `api/` + `deploy/` | Two runtimes, one repo |
| Dependency pins | Exact versions at least two weeks old | Supply-chain hygiene |

## Not yet specified
- Weighting edge cases decided without the user (stated in the spec): coefficients do not stack (highest wins); Saturday uses time-of-day coefficients only.
- Phase 4: real payloads of the user's RTIR 5 / IRIS 2.4 / Velociraptor 0.76 — clients written against documented APIs, verified by the user on their servers.

## Always / Never
- Always: role checks server-side; secrets write-only; audit every auth event and admin change; loading/empty/error states on every screen.
- Never: write to RTIR / IRIS / Velociraptor; store LDAP passwords; show fake success for unimplemented actions; commit secrets or real customer data.

## Progress
| Phase | Status |
| --- | --- |
| 0 Skeleton | done |
| 1 Authentication | done |
| 2 People & cases | done |
| 3 Planning | done |
| 4 Admin & integrations | done (acceptance on the real RTIR, IRIS and Velociraptor servers still to run, see docs/exploitation.md §6) |
| 5 Hardening | done |
