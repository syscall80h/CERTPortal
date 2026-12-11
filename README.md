# CERTPortal — DFIR Portal

Front end for the DFIR team: ongoing incidents, case workflow, team rotation and report library.

Built with Vue 3, Vite, TypeScript, Pinia and vue-router. Colors follow the Thales web palette
(navy `#00005c`, royal blue `#0816a1`, ground `#f4f9fb`); type is IBM Plex Sans / Mono, self-hosted.

## Run

```bash
npm install
npm run dev        # http://localhost:5173
npm test           # unit tests (store and formatting)
npm run build      # type-check + production build
```

## Structure

| Path | What lives there |
| --- | --- |
| `src/views/` | One component per route: overview, incidents, incident detail, team, reports |
| `src/components/` | `layout/` shell, `ui/` shared primitives, feature folders (`case/`, `incidents/`, …) |
| `src/stores/portal.ts` | Pinia store: loaded data, filters, incident mutations |
| `src/services/portalService.ts` | Data access interface; currently an in-memory mock (`mockData.ts`) |
| `src/composables/` | Drawer, toast, case actions, incident commands |
| `src/domain/` | Pure helpers: statuses, process steps, formatting |
| `src/styles/tokens.css` | Design tokens (colors, type, radii, motion) |

The data is sample data. To connect a real backend (TheHive / RTIR sync), implement `PortalService`
and register it with `setPortalService()`.
