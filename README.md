# RideScapes

**Singapore cycling, with evidence.** RideScapes is a working full-stack demo of an evidence-first cycling platform: heritage story rides, nature observation rides, photo itineraries and consent-based social rides on one mapped network.

The product's central rule is simple: **never turn missing data into a safety claim.** Official mapped geometry, verified connectors, rider observations and product estimates are shown as different things. Lamps support “mapped-lamp proximity coverage” only — never “well lit”. Heritage audio unlocks only after an on-site stop confirmation. Public maps use approximate locations.

> Demo status: all seeded routes and stories are labelled `demo_fixture`. Mapped lines are not field inspections, accessibility audits or safety assessments. The Android client source is included; an APK is not built in this repository snapshot because the Android SDK is not installed here.

## What is implemented

| Area | Working vertical slice |
| --- | --- |
| Web | Home, Map Explorer (with private saved places), Route Planner (map-click and saved-place endpoints), Route Detail, active ride/focus mode, Heritage, Nature, Parks & trees, Photo, Social rides, ride-leader console, profile/privacy, admin (people & sessions, system & storage, moderation, data, content, audit) |
| API | FastAPI `/api/v1`, 121 documented paths, typed error envelope, request IDs, rate limits, audit events, Prometheus metrics, OpenAPI |
| Data | PostgreSQL 16 + PostGIS, provenance-tracked LTA/HDB/NParks imports, 8,523-feature cycling-path snapshot, eight official NParks reference layers (parks, tracks, gardens, trees, habitat), demo lamp clip explicitly marked incomplete |
| Heritage | Sourced stops, historical/interpretive separation, stop-gated audio tokens, offline packages excluding audio |
| Nature | Consent-gated observation publication, moderation queue, grid-snapped approximate locations, coarse 500 m precision for sensitive categories |
| Photo | Separate riding line and photography points, arrival estimates, astronomical sun position, explicit permission attestation before publishing |
| Social | Leader role/profile checks, request/approval joins, exact meeting point withheld until approval, private chat, blocks, consent-gated location sharing |
| Moderation | Reports, verification/resolution, moderation actions, appeals, immutable audit trail, public reports with approximate locations only |
| Elevation | DEM provider abstraction, median smoothing, noise floor, terrain metrics, contours, hillshade; honest “unavailable” states |
| Drone flying | 228-zone official snapshot (CAAS UAFAs and airspace restrictions, NParks prohibited areas, MHA protected areas); 9 pre-generated bicycle access routes from MRT/building landmarks; OneMap check link on every zone |
| Android | Kotlin/Compose architecture, permission flows, foreground location service, geofence, camera, offline cache, secure token storage, API client |
| Tests | 105 backend tests (unit, API, PostGIS, route generation, route cards, elevation, consent, moderation, admin activity), 11 frontend unit tests, Playwright journeys and axe checks |
| Ops | Docker Compose stack, Alembic migrations, seed/reset, Makefile, CI workflow, k6 load-test script, runbook |

## Architecture at a glance

```mermaid
flowchart LR
  Web[Next.js web client<br/>App Router · React Query · Leaflet]
  Android[Kotlin / Compose<br/>optional client]
  Proxy[Next.js rewrite proxy<br/>/api · /media]
  API[FastAPI<br/>auth · routes · experiences · moderation]
  Worker[Arq worker<br/>imports · media · notifications]
  DB[(PostgreSQL 16<br/>PostGIS)]
  Redis[(Redis 7)]
  Media[(Local media / S3)]
  External[LTA · HDB · OneMap<br/>NEA · OpenTopoData<br/>OSM tiles]

  Web --> Proxy --> API
  Android --> API
  API --> DB
  API --> Redis
  API --> Media
  Worker --> DB
  Worker --> Redis
  API --> External
```

Full detail: [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md). The database map is in [docs/DATABASE.md](docs/DATABASE.md), and the generated OpenAPI document is [docs/openapi.json](docs/openapi.json).

## Quick start with Docker

```bash
cp .env.example .env
docker compose up --build -d          # PostGIS, Redis, API, web
docker compose --profile seed run --rm seed
# open http://localhost:3000
```

The seed job resets the database and generates demo media into the `backend_media` volume. It is intentionally a separate, explicit command.

API docs: <http://localhost:8000/docs> · OpenAPI JSON: <http://localhost:8000/openapi.json>

## Local development

### Prerequisites

- Python 3.12+
- Node.js 20+
- PostgreSQL 16 with PostGIS
- Redis 7 (optional for most API work; required for jobs and rate-limit storage)
- `make` (or run the commands directly)

### 1. Database

```bash
sudo -u postgres psql -c "CREATE USER ridescapes WITH PASSWORD 'ridescapes';"
sudo -u postgres psql -c "CREATE DATABASE ridescapes OWNER ridescapes;"
sudo -u postgres psql -d ridescapes -c "CREATE EXTENSION IF NOT EXISTS postgis;"
```

If PostGIS is not installed locally, use the Compose `db` service alone:

```bash
docker compose up -d db redis
```

### 2. Backend

```bash
python3 -m venv backend/.venv
backend/.venv/bin/pip install --upgrade pip
backend/.venv/bin/pip install -e "backend[dev]"
cp .env.example .env                    # development defaults are fine locally

cd backend
.venv/bin/alembic upgrade head
.venv/bin/python -m app.seeds.seed --reset
.venv/bin/uvicorn app.main:app --reload --port 8000
```

The base seed includes the Tiong Bahru heritage route plus twenty expansion routes across the island. To add only the expansion routes to an existing demo database without truncating it, run:

```bash
cd backend
.venv/bin/python -m app.seeds.heritage_expansion
```

The expansion seeder is additive and idempotent: it skips route slugs that already exist and commits the whole run as one transaction.

The nature expansion adds 61 stop-and-observe routes covering the cycling itineraries in `nature_path.md`, `nature_path2.md` and `nature_path3.md` and the nature places in `nature.md`: East Coast and Changi, Pulau Ubin and Coney Island, the northern coast, the western rural roads from Kranji to Lim Chu Kang, the Ulu Pandan and Alexandra canals, Tanah Merah's coastal approach, the Central Catchment and reservoirs, the Southern Ridges, and the Sungei Buloh/Kranji wetlands, including a two-centre walk-in route. Routes that visit a reserve, wetland or canopy walk are marked park-and-walk rather than pretending bicycles are allowed on every trail. To add them to an existing demo database:

```bash
cd backend
.venv/bin/python -m app.seeds.nature_expansion
```

It is additive and idempotent, like the heritage expansion. The route geometry is generated from OpenStreetMap cycling routing by `scripts/build_nature_expansion.py`; it is a demo planning approximation, not a field-verified route card.

### 3. Frontend

```bash
cd frontend
npm ci
npm run dev
```

The Next.js rewrite sends `/api/*` and `/media/*` to `API_INTERNAL_URL` (default `http://127.0.0.1:8000`), so the browser stays on one origin and httpOnly cookies work normally.

### Google sign-in (optional)

Google OAuth 2.0 is available as an optional sign-in method on `/login`; no RideScapes account or password is needed. The backend already implements the authorization-code flow with state validation, PKCE and automatic account provisioning.

1. In the [Google Cloud console](https://console.cloud.google.com/apis/credentials), configure the OAuth consent screen and create an **OAuth client ID** of type **Web application**.
2. Add authorised redirect URIs (exact match):
   - `https://ridescapes.fit/auth/callback/google` for the live site
   - `http://localhost:3000/auth/callback/google` for local development
3. Set the client values in `.env` and recreate the backend:
   ```bash
   RS_GOOGLE_CLIENT_ID=...apps.googleusercontent.com
   RS_GOOGLE_CLIENT_SECRET=...
   docker compose up -d --build backend frontend   # rebuild the UI too after code changes
   ```
4. Confirm `curl -fsS https://ridescapes.fit/api/v1/auth/oidc/providers` lists `google`; the login page then shows **Continue with Google**.

The redirect URI defaults to `${RS_FRONTEND_BASE_URL}/auth/callback/google`; set `RS_GOOGLE_REDIRECT_URI` only if the registered URI differs. First sign-in creates a rider account. If an account with the same email already exists, the Google identity is linked only when Google reports the email as verified. Other standards-compliant OIDC providers can be added as JSON via `RS_OIDC_PROVIDERS` (see `.env.example`); their callback route is `/auth/callback/<provider>`.

### Demo accounts

Password for every seeded account: `RideSafe!2026`.

| Role | Email |
| --- | --- |
| Rider | `chloe.rider@ridescapes.demo` |
| Ride leader | `aisha.leader@ridescapes.demo` |
| Content editor | `editor@ridescapes.demo` |
| Moderator | `moderator@ridescapes.demo` |
| Administrator | `admin@ridescapes.demo` |

## Tests and quality gates

```bash
# Backend: uses the separate ridescapes_test PostGIS database
cd backend && .venv/bin/pytest -q

# Frontend components and domain vocabulary
cd frontend && npm test

# TypeScript
cd frontend && npm run typecheck

# End-to-end (servers must be running)
cd frontend && npx playwright test tests/e2e/smoke.spec.ts

# WCAG axe checks (home, heritage, login, planner, map explorer)
cd frontend && npx playwright test tests/e2e/accessibility.spec.ts
```

Backend tests set `RS_DATABASE_URL` to `ridescapes_test`; they create/drop only the application tables in that database. The test suite covers auth/session rotation, CSRF, heritage stop gating, nature privacy and moderation, photo publishing, social joins/privacy/blocks, report lifecycle, PostGIS viewport queries and route generation.

## Data sources and attribution

| Data | Publisher / licence | How RideScapes uses it |
| --- | --- | --- |
| Cycling Path Network (GEOJSON), dataset `d_8f468b25193f64be8a16fa7d8f60f553` | Land Transport Authority, Singapore Open Data Licence | Operational routing network; mapped geometry only, never a safety claim |
| Park Connector Loop, dataset `d_a69ef89737379f231d2ae93fd1c5707f` | National Parks Board, Singapore Open Data Licence | Official indicative display layer (878 features, 1,177 line parts); separate from the routing graph |
| NParks Parks and Nature Reserves, dataset `d_77d7ec97be83d44f61b85454f844382f` | National Parks Board, Singapore Open Data Licence | Official indicative managed-area boundaries (462 features); reference layer only |
| NParks Tracks, dataset `d_306cc1018cb733346681883ee6d73054` | National Parks Board, Singapore Open Data Licence | Official indicative tracks (15,425 features → 23,453 LineString rows) with source access flags; not a field-verified cycling route |
| Nature Playgardens, dataset `d_0bb9834ae2256f7840bd6cb5129d1113` | National Parks Board, Singapore Open Data Licence | 35 point locations; current play features and arrangements must be checked |
| Community in Bloom (CIB), dataset `d_f91a8b057cfb2bebf2e531ad8061e1c1` | National Parks Board, Singapore Open Data Licence | 1,772 indicative garden access points; gardens may not be publicly accessible |
| Heritage Road Green Buffers, dataset `d_9233bdb05de067c3b3db21b836467a6a` | National Parks Board, Singapore Open Data Licence | 5 indicative buffer polygons; not a legal survey |
| Tree Conservation Area, dataset `d_52b9eabe398353bd6acd9aee15b13f72` | National Parks Board, Singapore Open Data Licence | 2 indicative gazetted boundaries; check current Parks and Trees Act guidance |
| Coastal and Marine Habitat Map 2010/2011, dataset `d_37d905893542417ee27c2f9153c08330` | National Parks Board, Singapore Open Data Licence | 21,916 historical habitat polygons; not current extent or public access |
| Heritage Trees, dataset `d_644ff187b6d14d6316f47284a4a6c81f` | National Parks Board, Singapore Open Data Licence | 255 mapped tree points with NParks record links; not public access points |
| HDB Cycling Paths Under-Construction, dataset `d_9e363d0eb7910dc7f53c44e4fe654586` | Housing & Development Board, Singapore Open Data Licence | Separate planning layer; never routed over |
| LTA Lamp Post, dataset `d_ca109de3e83efdd9a10bc5f3dda70a98` | Land Transport Authority, Singapore Open Data Licence | Demo corridor clip (1,130 features). Incomplete; proximity indicator only |
| Prohibited Drone flying areas at NParks Nature Reserves, Nature Parks and Gardens, dataset `d_15457a8f67905fb6ed890fca2ebac5f7` | National Parks Board, Singapore Open Data Licence | Official prohibited-area boundaries in the drone layer |
| OneMap Drone Query + CAAS AIP ENR 5.5 | Civil Aviation Authority of Singapore, Ministry of Home Affairs, Singapore Land Authority | Point-in-time UAV zone snapshot; OneMap remains the authoritative check |
| OneMap geocoding | Singapore Land Authority | Place search; attribution shown in the UI |
| NEA weather (`api.data.gov.sg`) | National Environment Agency | Short-horizon previews; unavailable states are explicit |
| OpenTopoData / SRTM 30 m | OpenTopoData + NASA SRTM | Approximate terrain only; surface elevation, not bridge deck or underpass |
| OpenStreetMap tiles | © OpenStreetMap contributors, ODbL | Basemap; separate from official path geometry |
| Heritage sources | NHB Roots, URA conservation material, other cited sources | Per-stop source list; factual content separated from editorial interpretation |

Archived snapshot dates, checksums and modifications are in `backend/data/fixtures/*.provenance.json`. More detail: [docs/DATA_SOURCES.md](docs/DATA_SOURCES.md).

The demo lamp dataset is deliberately **not** presented as complete lamp coverage. An absent lamp means only that no lamp is mapped in this clip.

## Privacy outline

- Profile home area is approximate by design. Public profile and observation publication require separate recorded consents.
- Exact observation coordinates are visible to the observer and moderators only. Public observations use a grid-snapped point; sensitive categories use 500 m precision; restricted categories are private-only.
- Social rides publish an approximate meeting area. Exact meeting point, chat and participant list are revealed only after host/leader approval. Pending requests stay private to hosts and leaders.
- Precise social location sharing requires two explicit consents (`social_location_sharing` and `location_precise`), expires automatically and has an immediate stop control.
- Browser sessions do not record continuous location. Location history is an opt-in Android foreground-ride feature with a 30-day default retention and user deletion.
- Users can export their data, delete location history, block other users and request account deletion.
- Audit events record actions, not hashed raw locations; public reports never expose reporter identity.

Full policy outline: [docs/PRIVACY.md](docs/PRIVACY.md).

## Deployment notes

1. Set `RS_ENVIRONMENT=production`, a 32+ character random `RS_SECRET_KEY`, `RS_COOKIE_SECURE=true`, explicit `RS_CORS_ORIGINS`, and `RS_MEDIA_SKIP_SCAN=false`.
2. Put the API and web client behind TLS. If a reverse proxy terminates TLS, set `RS_TRUST_PROXY_HEADERS=true` only when the proxy strips client-supplied forwarding headers.
3. Run `alembic upgrade head` as a release step. The backend container also runs it at startup for convenience; a dedicated migration job is preferable at scale.
4. Use S3-compatible object storage (`RS_MEDIA_STORAGE=s3`) and a real malware scanner. The local default deliberately skips scanning for offline development only.
5. Configure Redis persistence/alerts, database backups and restore drills, Sentry (`RS_SENTRY_DSN`), and Prometheus scraping of `/metrics`.
6. Seed data is for demonstration. Do not run the reset seed against production; the CLI refuses production imports unless `RS_ALLOW_PRODUCTION_IMPORT=yes`.
7. OpenStreetMap tiles are subject to the tile provider's usage policy. For production, use a provider with an appropriate plan and attribution.

Operational procedures: [docs/RUNBOOK.md](docs/RUNBOOK.md). Security model: [docs/SECURITY.md](docs/SECURITY.md). Moderation workflow: [docs/MODERATION.md](docs/MODERATION.md).

## Repository map

```
backend/
  app/api/v1/          FastAPI routers (auth, map, routes, heritage, nature, photo, social, reports, admin)
  app/services/        domain logic: routing, elevation, heritage gating, observations, moderation, social, media
  app/ingest/          source adapters, ETL validation, provenance and dry-run support
  app/models/          SQLAlchemy models and enums
  app/seeds/           sourced demo content and reset seed
  alembic/             schema migrations
  tests/               unit, API, spatial and route-generation tests
frontend/
  app/                 App Router pages
  components/          map, evidence, sun timeline, shell and UI primitives
  lib/                 API client, auth, types, formatting, evidence vocabulary
  tests/unit/          Vitest component/domain tests
  tests/e2e/           Playwright journeys and axe checks
mobile/android/        Kotlin/Compose client source and Android architecture
docs/                  architecture, database, plan, data, privacy, security, moderation, runbook, OpenAPI
loadtests/             k6 scripts for map and route endpoints
```

## Known limitations

- Demo content and media are synthetic and clearly labelled. There are no real user counts, testimonials, partners or legal venue permissions.
- The 8,523-feature LTA cycling-path snapshot and the 2.9 MB HDB under-construction snapshot are committed under `backend/data/fixtures/`. The lamp layer is deliberately a 1,130-feature demo corridor clip. Re-downloading sources is documented in `docs/DATA_SOURCES.md`.
- Live weather, OneMap and OpenTopoData calls require network access. When they fail, the API returns explicit unavailability instead of inventing values.
- The UAV flying-zone layer is a dated snapshot, not an airspace clearance. It is not exhaustive and does not replace OneMap Drone Query; temporary restrictions can change at any time. Pre-generated access routes are trip-planning aids, not field-verified route cards or permission to fly.
- The eight NParks reference layers are context, not access permission. Mapped park boundaries, habitat polygons, heritage road buffers, tree locations and track access flags can be incomplete, stale or indicative and are not opening-hours, access, safety or cycling-permission statements. None of these layers is used by the route planner.
- The Android source has not been compiled in this environment (no Android SDK). Build steps are in `mobile/android/README.md`.
- Load-test numbers are only meaningful on the target deployment; the included k6 script defines the scenario, not a promised capacity.

## Licence and attribution

Application code in this repository is demo code. Third-party datasets retain their publishers' licences and attribution requirements; see [docs/DATA_SOURCES.md](docs/DATA_SOURCES.md). Generated demo imagery and synthetic narration are marked CC BY 4.0 in the seed data and are not photographs or human recordings.
