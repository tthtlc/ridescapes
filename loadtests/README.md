# Load tests

The k6 scenario exercises the two read paths that matter most:

- `/api/v1/map/features` across dense and moderate Singapore viewports, with the operational, planning, heritage, nature, photo and social layers requested.
- `/api/v1/routes/preview` across three coordinate pairs, accepting a successful route or an honest `422`/`503` as a valid response for connectivity coverage.

## Run

```bash
# API and seeded database running
BASE_URL=http://127.0.0.1:8000 k6 run loadtests/map-and-routes.js

# Optional authenticated run (route preview is public; this exercises rate-limit identity)
TOKEN=<access-token> BASE_URL=https://staging.example k6 run loadtests/map-and-routes.js
```

Thresholds:

- `http_req_failed` < 2%.
- Map p95 < 1.5 s.
- Route preview p95 < 2.5 s.
- Custom `ridescapes_error_rate` < 2% (5xx or 429).

These are starting budgets, not claims about this environment. Record the host, database size, dataset version, worker count, connection pool size and p95/p99 before comparing runs.

## What to watch

- Map query plan for `ST_Intersects` on `cycling_path_segments.derived_geometry`; verify the GiST index is used at dense bboxes.
- `limit_per_layer` truncation and response size; the default demo uses 500 per layer.
- Route preview CPU (NetworkX graph build) and segment count; preview is the most expensive public endpoint.
- Postgres connection saturation across API replicas; pool size × replicas must fit the database plan.
- Redis availability. Rate limiting fails open by design; if Redis is down, expect higher throughput and no 429s.
- Elevation/weather provider latency; cached elevation profiles should dominate after warm-up.

Do not run this against production without permission. It is a read-only scenario but still consumes database and provider capacity.
