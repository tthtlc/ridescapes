# Operational runbook

## Surfaces

| Surface | URL / command |
| --- | --- |
| Web | `http://localhost:3000` |
| API | `http://localhost:8000/api/v1` |
| Swagger UI | `http://localhost:8000/docs` |
| OpenAPI | `http://localhost:8000/openapi.json`, generated copy at `docs/openapi.json` |
| Liveness | `GET /healthz` |
| Readiness | `GET /readyz` (database + PostGIS, Redis) |
| Product health | `GET /api/v1/health` |
| Metrics | `GET /metrics` (Prometheus text) |

## Start and stop

### Local

```bash
# Postgres/PostGIS and Redis only
docker compose up -d db redis

cd backend
.venv/bin/alembic upgrade head
.venv/bin/uvicorn app.main:app --reload --port 8000

cd frontend
npm run dev
```

### Docker

```bash
cp .env.example .env
docker compose up --build -d
docker compose --profile seed run --rm seed   # demo reset, once
docker compose ps
docker compose logs -f backend
```

### Production shape

Run migrations as a release job before rolling new API containers. Terminate TLS at a proxy; set `RS_COOKIE_SECURE=true`, `RS_ENVIRONMENT=production`, a strong `RS_SECRET_KEY`, explicit CORS origins and media scanning enabled. Set `RS_TRUST_PROXY_HEADERS=true` only if the proxy strips untrusted forwarding headers. Keep `/metrics` and `/docs` on an internal listener or IP allowlist if they are not meant to be public.

### Google sign-in

The login page offers Google OAuth 2.0 when the backend has a Google client configured. Sign-in uses the authorization-code flow with server-side single-use `state` and PKCE; first sign-in provisions a rider account, and an existing account is linked only when Google reports the email as verified.

1. Google Cloud console → **APIs & Services → Credentials** → **Create credentials → OAuth client ID → Web application**.
2. Authorised redirect URIs (exact match): `https://ridescapes.fit/auth/callback/google` and, for local development, `http://localhost:3000/auth/callback/google`.
3. Configure the consent screen (External is fine; while in Testing only listed test users can sign in).
4. Add to `.env` and recreate the API:
   ```bash
   RS_GOOGLE_CLIENT_ID=...apps.googleusercontent.com
   RS_GOOGLE_CLIENT_SECRET=...
   docker compose up -d --build backend
   ```
5. Verify: `curl -fsS https://ridescapes.fit/api/v1/auth/oidc/providers` lists `google`, and `/login` shows **Continue with Google**.

The redirect URI defaults to `${RS_FRONTEND_BASE_URL}/auth/callback/google`; override with `RS_GOOGLE_REDIRECT_URI` only when the URI registered at Google differs. Incomplete credentials are ignored, so leaving the variables blank disables the button. Generic OIDC providers remain configurable through the JSON `RS_OIDC_PROVIDERS` setting.

## Health checks and first response

```bash
curl -fsS http://localhost:8000/healthz
curl -fsS http://localhost:8000/readyz
curl -fsS http://localhost:8000/api/v1/health
curl -fsS http://localhost:8000/metrics | head
```

`readyz` returns 503 when the database/PostGIS or Redis check fails. Inspect the JSON `checks` object; do not expose credentials in logs.

Common causes:

| Symptom | Check |
| --- | --- |
| `database: error` | Postgres container health, credentials, `pg_isready`, connection limits, migrations |
| `postgis: error` | Extension missing in the target database; run `CREATE EXTENSION postgis` as a superuser |
| `redis: error` | Redis container, auth, memory/eviction, network policy |
| Web 502 on `/api` | `API_INTERNAL_URL` in the frontend runtime/build; backend readiness; proxy rewrite |
| Map features empty | Active cycling-path version, bbox, layer selection, import job status |
| Login succeeds then 401 | Clock skew, JWT secret mismatch across API replicas, cookie domain/secure settings |

## Database migrations

```bash
cd backend
.venv/bin/alembic current
.venv/bin/alembic upgrade head
.venv/bin/alembic downgrade -1      # only if the migration is reversible and reviewed
```

Rules:

- Back up before a destructive migration.
- Run migrations once, not concurrently from every API replica.
- Additive changes first (new nullable column/table), deploy code, backfill, then enforce constraints in a later release.
- Never edit a released migration; add a forward migration.
- Verify PostGIS extension and GiST indexes after a major upgrade.

## Seeding and demo reset

```bash
cd backend
.venv/bin/python -m app.seeds.seed --reset
```

This truncates all application tables and regenerates media. It is development/demo only. The CLI refuses production imports without `RS_ALLOW_PRODUCTION_IMPORT=yes`. In Docker:

```bash
docker compose --profile seed run --rm seed
```

## Data import procedure

1. Download the source. Verify publisher, licence and update date.
2. Update the provenance JSON (retrieval time, source last-updated, checksum, modifications, attribution).
3. Run `--dry-run` and inspect counts/validation errors.
4. Run the import as a new version label.
5. Check `/api/v1/map/layers`, a viewport query and a route preview.
6. Record the import job id and operator.
7. Retain the previous version until the new one is validated; then mark it inactive.

```bash
cd backend
.venv/bin/python -m app.ingest.cli cycling-paths --file data/fixtures/lta_cycling_paths_2026-07-14.geojson --version lta-2026-07-14 --dry-run
.venv/bin/python -m app.ingest.cli cycling-paths --file data/fixtures/lta_cycling_paths_2026-07-14.geojson --version lta-2026-07-14
```

NParks reference datasets use one adapter with a required dataset kind:

```bash
.venv/bin/python -m app.ingest.cli nparks-reference --dataset nparks_tracks \
  --file data/fixtures/nparks_tracks_2026-10-30.geojson --version NPARKS-TRACKS-2026-10-30 --dry-run
```

The additive seeder imports all eight committed NParks fixtures, creates their map-layer rows and skips
unchanged checksums. It never truncates tables and is safe against the running demo database:

```bash
.venv/bin/python -m app.seeds.nparks_reference
```

After any NParks refresh, verify `/api/v1/nparks/datasets`, `/api/v1/map/layers` and a
`/api/v1/map/features?layers=nparks_parks,nparks_tracks` viewport query.

## Backups and restore

- Use managed PostGIS point-in-time recovery or `pg_dump -Fc` at least daily; retain according to policy.
- Back up media separately (S3 versioning/lifecycle or volume snapshots).
- On the Docker Compose host, the full backup/reinstall procedure is in `docs/MIGRATION_DOCKER.md`:
  `sudo ./scripts/backup_ridescapes_docker.sh` creates a single bundle with the app files + `.env`,
  `pg_dump -Fc` of `ridescapes`, the `backend_media` volume, nginx vhosts and `/etc/letsencrypt`;
  `sudo ./scripts/restore_ridescapes_docker.sh <bundle>` rebuilds the stack on a fresh machine.
- Test restore quarterly into an isolated environment.
- Redis is not the source of truth for sessions (refresh tokens are in Postgres), but loss of rate-limit counters is acceptable; jobs may be retried.

Restore drill:

```bash
pg_restore -d ridescapes_restore --clean --if-exists ridescapes.dump
cd backend && RS_DATABASE_URL=... .venv/bin/alembic current
# run smoke tests against the restored database before switching traffic
```

## Media operations

- Local development: `RS_MEDIA_DIR` (default `./media`, Compose `/data/media`).
- Production: private S3-compatible bucket, signed URLs, no public ACL, lifecycle for orphans.
- If uploads fail: check MIME/size limits, Pillow decode, disk/S3 credentials, scan status. Rejected media stays private.
- Heritage audio 403s are expected without a stop unlock/token. Check `heritage_stop_progress.unlocked_until` and the token hash match; never log raw tokens.

## Moderation operations

- Queue: `GET /api/v1/moderation/queue` as moderator/admin.
- Verify/resolve reports; add resolution notes; do not edit audit rows.
- Appeals should be assigned to a different moderator.
- Public reports remain private until verified/resolved; public serialization uses approximate points.
- Export aggregate moderation counts for transparency reporting; never export reporter identity or precise locations.

## Security incidents

1. Revoke sessions: ask affected users to `logout-all`, or run a targeted database update on `refresh_tokens` (revoked_at) after approval.
2. Rotate `RS_SECRET_KEY` to invalidate all access tokens (forces re-login), then rotate provider/database credentials.
3. Preserve request IDs, audit events and logs; do not copy precise locations into tickets.
4. Follow the privacy/notification plan; involve counsel.
5. After recovery, add a regression test and update this runbook.

## Performance and load

- Map: viewport queries are GiST-indexed; per-layer limits cap responses. Monitor p95 for `/api/v1/map/features` at dense bboxes.
- Route preview: graph build is per request; monitor p95 and segment counts. Cache or precompute graphs if usage grows.
- Elevation: external provider latency dominates; cached profiles are reused when the geometry hash/DEM version matches.
- Load test: `k6 run loadtests/map-and-routes.js` with `BASE_URL` and an authenticated token if needed. Treat results as environment-specific.
- Scale API horizontally; Postgres connection pool sizing must account for replicas. Move rate limiting entirely to Redis and keep it on in production.

## Logs and observability

- JSON logs include request id, route, status and duration; query strings with locations are intentionally omitted.
- Correlate a user report with `X-Request-ID`.
- Scrape `/metrics` for request count/latency; alert on 5xx rate, readiness failures, import failures, refresh-token reuse, queue backlog and provider errors.
- Sentry is optional via `RS_SENTRY_DSN`; scrub precise locations before enabling.

## Rollback

- Web: deploy the previous standalone image. The API rewrite target is build-time; keep `API_INTERNAL_URL` stable.
- API: roll back the image only if the schema remains backward compatible. If a migration is not backward compatible, roll forward with a fix.
- Data: restore the pre-migration backup only after deciding how to handle writes since the backup.
- Media: keep the previous bucket/volume version; do not delete originals on rollback.

## Known demo limits

- No APK build in this environment.
- Media scanning, email/push delivery and production-level rate limiting/alerting are not configured.
- The demo seed and local media are not production data.
- The axe suite covers public pages; authenticated member/admin pages need a separate seeded-session pass.
