# Architecture

RideScapes is a modular monolith: one FastAPI application, one PostgreSQL/PostGIS database, Redis-backed jobs and rate limits, and a separate Next.js client. The split is deliberate for a demo-sized team: domain boundaries are explicit in `app/services`, but transactions stay simple and spatial integrity is enforced by one database.

## System context

```mermaid
flowchart TB
  subgraph Client
    Browser[Next.js App Router<br/>React 19 · React Query · Leaflet]
    Android[Kotlin / Compose<br/>optional Android client]
  end

  subgraph Edge
    Rewrite[Next.js rewrites<br/>/api/* · /media/*]
  end

  subgraph Application
    API[FastAPI /api/v1]
    Worker[Arq worker]
  end

  subgraph Data
    PG[(PostgreSQL 16 + PostGIS)]
    Redis[(Redis 7)]
    Store[(Local media or S3)]
  end

  subgraph Providers
    LTA[LTA cycling paths & lamps]
    NParks[NParks park connectors]
    HDB[HDB under-construction]
    SLA[OneMap geocoding]
    NEA[NEA weather]
    DEM[OpenTopoData / local DEM]
    OSM[OpenStreetMap tiles]
  end

  Browser --> Rewrite --> API
  Android --> API
  API --> PG
  API --> Redis
  API --> Store
  Worker --> PG
  Worker --> Redis
  API -. ingestion jobs .-> LTA
  API -. ingestion jobs .-> HDB
  API --> SLA
  API --> NEA
  API --> DEM
  Browser --> OSM
```

The web client never talks to Postgres or Redis directly. It uses same-origin `/api` and `/media`; the Next.js server proxies those to `API_INTERNAL_URL`. This keeps httpOnly refresh cookies and CSRF cookies on one origin, and avoids exposing the API host to the browser.

## Request lifecycle

```mermaid
sequenceDiagram
  participant B as Browser
  participant N as Next.js rewrite
  participant F as FastAPI
  participant D as PostGIS
  participant R as Redis

  B->>N: GET /api/v1/map/features?bbox=...
  N->>F: proxy with cookies/headers
  F->>F: request ID, security headers, rate limit
  F->>R: rate-limit counters (when enabled)
  F->>D: bbox query per requested layer
  D-->>F: features + provenance columns
  F->>F: serialization + truncation metadata
  F-->>N: JSON envelope
  N-->>B: JSON + cache headers
```

Key middleware order is defined in `app/main.py`: request context and logging, proxy/security headers, CORS, rate limiting, then routers. Errors use a consistent envelope:

```json
{"error": {"code": "not_at_stop", "message": "...", "details": {"distance_m": 142.3, "radius_m": 75}, "request_id": "..."}}
```

`X-Request-ID` is accepted or generated and echoed. Unexpected exceptions are logged with the request ID and never leak stack traces.

## Backend modules

| Module | Responsibility |
| --- | --- |
| `app/api/v1/auth.py` | Registration, password login, OIDC, refresh rotation/reuse detection, logout |
| `app/api/v1/me.py` | Profile, preferences, consents, export, deletion, blocks, notifications, location history |
| `app/api/v1/saved_places.py` | Private saved places for map exploration and Route Planner endpoints |
| `app/api/v1/network.py` | Cycling path search/detail/evidence, connectors |
| `app/api/v1/map.py` | Layer catalogue, viewport features, map configuration |
| `app/api/v1/routes.py` | Route CRUD, preview/generation, elevation, GPX/GeoJSON, evidence, offline packages |
| `app/api/v1/heritage.py` | Heritage routes, sourced stops, stop-gated progress and audio, offline packages |
| `app/api/v1/nature.py` | Nature routes, observation categories, observations, report/moderation status |
| `app/api/v1/photo.py` | Viewpoints, itineraries, sun/weather preview, publish |
| `app/api/v1/social.py` | Rides, joins/approvals, messages, location sharing, leader checklists, matching |
| `app/api/v1/reports.py` | Path reports, moderation queue/actions/appeals |
| `app/api/v1/admin.py` | Overview, people/session activity, system/storage metrics, content, data sources, imports, audit |
| `app/services/route_planner.py` | Explainable graph search over mapped geometry |
| `app/services/elevation.py` | Provider abstraction, profiles, contours, hillshade, duration estimates |
| `app/services/heritage.py` | Source withholding, proximity unlock, playback tokens, media gating |
| `app/services/observations.py` | Privacy snapping, consent, moderation-aware serialization |
| `app/services/photo.py` | Viewpoint selection, riding/photo point separation, arrival estimates |
| `app/services/social.py` | Matching, visible ride serialization, participant privacy |
| `app/services/moderation.py` | Report transitions, moderation actions, appeals, queue |
| `app/services/content_policy.py` | Rejects unsupported safety/accessibility/lighting claims |
| `app/services/lighting.py` | Mapped-lamp proximity evidence, never a lighting assertion |
| `app/services/sun.py` | Astronomical sun conditions/position, Singapore timezone |

## Data and evidence model

Every spatial object carries, or joins to, a `source_category` and `evidence_status`:

- `official_mapped` — published by LTA/HDB/other official publisher; still not field verification.
- `verified_connector` — dated review + evidence link; an access link, not a continuous path.
- `user_observation` — rider report with review state.
- `product_estimate` — inferred links, DEM terrain, arrival estimates.
- `manual_curation` — reviewed editorial content with sources/permission notes.
- `planning_information` — planned/under-construction; never routed over.

The planner traverses only `cycling_path_segments` from the active `CyclingPathVersion` plus `verified_connectors`. It may create short inferred endpoint links, split a mapped segment where another segment's endpoint touches its interior (a T-junction within 5 m), and create start/end access links, but labels any inferred gap as `unverified_connector` / `access_link` with product-estimate provenance. It refuses when there is no active dataset or no connected mapped path. It does not infer crossings; `crossing_count` is explicitly `null` with `not_available_in_source`.

## Route generation

1. Load the latest active `CyclingPathVersion`.
2. Select indexed segments intersecting a bbox around the endpoints (500 m pad).
3. Build graph nodes from rounded endpoint coordinates; edges hold original coordinates, length, source category, evidence status and section metadata.
4. Add short inferred links between nearby endpoints, split mapped segments where another segment ends on their interior (T-junction), and add explicit verified connectors.
5. Snap start/end to the nearest node; reject if more than 400 m away.
6. Run Dijkstra variants (`most_mapped`, `most_direct`), optionally penalising unverified links and steep DEM gradients.
7. Compose alternatives with sections, duration ranges, mapped coverage, unverified count, lighting proximity, elevation, weather, evidence and limitations.

The result is a planning aid. It is never labelled safe, accessible or lit.

## Elevation and contours

`ElevationProvider` has OpenTopoData, local raster (`rasterio` extra) and disabled implementations. `compute_profile_from_values` median-smooths raw samples, applies a conservative noise floor (10 m for 30 m SRTM) and 200 m gradient windows, then reports ascent/descent, max sustained gradient, steepness class, DEM high points and confidence. Contours use marching squares over a sampled grid; hillshade returns a PNG with source/resolution metadata. When the DEM is unavailable, responses say so and widen duration uncertainty rather than defaulting to flat terrain.

## Authentication and consent

Browser sessions use an httpOnly, SameSite=Lax refresh cookie plus a readable CSRF cookie; JavaScript echoes the CSRF token in `X-CSRF-Token` on refresh/logout. Native clients receive the refresh token in the response and use rotation. Refresh tokens are stored as SHA-256 hashes, grouped in families; reuse of a rotated token revokes the family. Access tokens are short-lived HS256 JWTs with issuer/audience/expiry checks.

Consent is append-only history in `consent_records`, not a boolean on the user. Services call `require_consent` for precise location, observation publication, social sharing and similar actions. Revocation creates a new record; it does not rewrite history.

## Media

Uploads are validated by MIME, size and image decode; EXIF is stripped; audio is normalized; files are stored locally or through an S3-compatible abstraction. Heritage audio is `stop_unlocked` and served via a short-lived HMAC signature plus a playback token tied to a server-recorded stop unlock. Audio is excluded from offline packages by design.

## Background jobs

Arq is wired for dataset imports, media processing and notification fan-out. The worker shares the same domain services and database. Import jobs are represented by `data_import_jobs` with counts, validation errors, checksums and provenance. CLI imports are idempotent per source/version and refuse production writes unless explicitly allowed.

## Frontend architecture

- App Router route groups: `(app)` for the shell, `(auth)` for focused auth pages, `(focus)` for the active-ride mode.
- React Query owns server state; local UI state stays in components. Mutations invalidate the relevant query keys.
- `lib/api.ts` normalizes API errors and attaches bearer tokens for authenticated calls. Cookie refresh remains the browser path.
- Leaflet is loaded client-side only. The map explorer requests features by viewport, treats planning layers as a separate overlay, and uses `preferCanvas` plus marker clustering for density.
- Evidence is encoded by label, swatch pattern and text as well as colour. `components/evidence.tsx` is the single vocabulary source.
- `SunTimeline` uses a full-day band for context and a zoomed arrival-window inset so a 90-minute photo sequence is readable.
- The active ride is a minimal stop card: no turn-by-turn, no speed target, no live map gaze while moving.

## Deployment shape

- Stateless API containers behind TLS.
- One managed PostGIS database; one Redis; object storage for media in production.
- Next.js standalone container, same-origin proxy to the API.
- Migrations as a release job; seed as an explicit demo-only job.
- Metrics at `/metrics`, health at `/api/v1/health`, structured JSON logs, optional Sentry.

See [RUNBOOK.md](RUNBOOK.md) for procedures and [SECURITY.md](SECURITY.md) for the threat model.
