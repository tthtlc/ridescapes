# Security model

This document covers the demo's controls and the gaps that must close before a production launch. It is a working threat model, not a certification.

## Assets

- Account credentials and session tokens.
- Precise locations, home areas, emergency contacts and private chat.
- Nature observations, photos and sensitive wildlife locations.
- Heritage publisher content and audio rights.
- Dataset provenance/version integrity and audit history.
- Moderation decisions and appeals.

## Trust boundaries

1. Browser / Android client → Next.js rewrite or API.
2. API → PostGIS, Redis, media storage.
3. API → external providers (OneMap, NEA, OpenTopoData, S3).
4. Staff roles → moderation/admin surfaces.
5. Ingested third-party files → database and map rendering.

## Authentication and session controls

- Argon2id password hashing (`time_cost=3`, 64 MiB memory, parallelism 4), dummy verification for unknown emails to reduce timing differences.
- Password policy: minimum 10 characters, at least two character classes, common-password rejection.
- Short-lived HS256 access JWTs with issuer, audience, expiry and type checks.
- Refresh tokens are random 48-byte values stored only as SHA-256 hashes, grouped in families. Rotated-token reuse revokes the family (integration-tested).
- Browser refresh tokens use httpOnly, SameSite=Lax cookies; CSRF token is a separate cookie echoed in `X-CSRF-Token` for cookie-based refresh/logout.
- Logout revokes the presented refresh token; `logout-all` revokes all active sessions.
- OIDC providers (including Google) are configured explicitly; no implicit provider is enabled by default.
- OIDC sign-in uses the authorization-code flow with a server-side, single-use `state` (CSRF) and PKCE S256 (code interception defence).
- An OIDC identity is linked to an existing account by email only when the provider reports that email as verified; otherwise the link is refused. First sign-in creates a passwordless rider account.

### Gaps

- No email verification, MFA, device management, or step-up auth for administrators in the demo.
- Access tokens cannot be individually revoked before expiry; keep TTL short in production and use `logout-all`/refresh revocation.
- No breached-password check or login lockout beyond rate limiting.

## Authorization

- Role dependencies: rider, ride leader, content editor, moderator, administrator. Administrators always pass role checks.
- Ownership checks precede writes (photo itineraries, observations, messages, blocks).
- Social visibility checks hide blocked users and pending requests; exact meeting point is released only after approval.
- Heritage audio requires both an active stop unlock and a matching unhashed playback token; an arbitrary token returns 403.
- Moderators cannot moderate themselves; only admins can moderate admins.
- Public serializers select approximate points and omit reporter identity, exact observations and private emails.

### Gaps

- Fine-grained object permissions are enforced in services, not a policy engine. Add authorization tests for every new staff action.
- No separation-of-duties rule preventing a moderator from reviewing their own appeal path.

## Input, output and injection

- SQLAlchemy parameter binding; no string-built SQL except table-name truncation in seed/test utilities from trusted metadata.
- Pydantic bounds on coordinates, lengths, enums and list sizes.
- GeoJSON is converted through Shapely/GeoAlchemy; invalid geometry and CRS are rejected during ingest.
- React escapes rendered text; no `dangerouslySetInnerHTML` in application pages.
- Public copy is scanned for unsupported safety/lighting claims.
- `Permissions-Policy` restricts camera/geolocation; API responses use `default-src 'none'` CSP and `no-store`.
- `X-Content-Type-Options`, `X-Frame-Options: DENY`, `Referrer-Policy: no-referrer` and HSTS (production) are set.

### Gaps

- Add a strict browser CSP at the Next.js edge with nonces for any third-party scripts; the API CSP does not protect HTML pages.
- Add HTML sanitization only if editor-supplied rich text is introduced.

## Uploads and media

- MIME/size validation, Pillow decode, EXIF stripping, re-encode; audio transcoding to a normalized format.
- Media access policies: `public`, `private`, `stop_unlocked`.
- Heritage audio URL is HMAC-signed with short expiry and requires a playback token tied to a stop unlock.
- Offline packages exclude audio.

### Gaps

- Virus scanning is skipped in development by config. Production startup refuses `media_skip_scan=true`; wire ClamAV or a managed scanner and quarantine failures.
- Add image moderation for public observations and photo routes.
- Object storage should be private, with signed URLs and lifecycle rules; no public bucket.

## Rate limiting and abuse

- Fixed-window Redis counters by authenticated user or IP; separate auth limits; `Retry-After`; fail-open only on Redis outage.
- Registration, login, reports, observations, rides and messages are bounded by limits and schema lengths.
- Blocks are bidirectional in visibility/matching.

### Gaps

- Rate limiting is disabled in tests and can be bypassed if Redis is unavailable (availability choice). Production should alert on fail-open.
- Add per-account login throttling, disposable-email controls, invite controls for leaders and spam signals for chat.
- No CAPTCHA/bot challenge; consider only where abuse is observed.

## SSRF, external providers and secrets

- Provider URLs are configured server-side; user input is never used as a fetch URL.
- OneMap/NEA/OpenTopoData calls use timeouts and fixed base URLs.
- Secrets come from environment variables. Production validation rejects default/short `RS_SECRET_KEY`, insecure cookies and skipped media scanning.
- `.env` is Git-ignored; only `.env.example` is committed.

### Gaps

- Add egress allowlists for provider hosts in production.
- Rotate provider keys and database credentials; use a secrets manager rather than compose env.
- Validate/limit Overpass bbox and feature count (already capped at 20,000) and monitor egress volume.

## Logging and audit

- Structured logs include method, path (no query string), route, status, duration, request id, user id; IP is stored only as a keyed hash where needed.
- `audit_events` is append-only with actor, action, entity, before/after and request id.
- Sensitive query strings (bbox/location) are deliberately excluded from access logs.
- The API returns request ids for support correlation.

### Gaps

- Add log retention/access policy and PII scrub tests for structured logging.
- Ship audit events to tamper-evident storage; database admins can currently alter tables.
- Add alerting for refresh-token reuse, repeated 403s, moderator action spikes and import failures.

## Dependency and supply chain

- Python and Node dependencies are pinned in `pyproject.toml` ranges / `package-lock.json`.
- `npm audit` currently reports transitive dev-dependency advisories; review before shipping production bundles.
- Docker images should be pinned by digest, scanned and rebuilt on a schedule.
- CI should run `pip-audit`, `npm audit --omit=dev`, secret scanning and container scanning.

## Incident response checklist

1. Contain: revoke refresh families, rotate `RS_SECRET_KEY` (invalidates all access tokens), disable affected provider keys.
2. Assess: use request IDs, audit events, import checksums and access logs; do not copy precise locations into tickets.
3. Notify: follow the privacy policy and regulator timelines; involve counsel.
4. Recover: restore from tested backups, verify PostGIS integrity, re-run migrations and smoke tests.
5. Learn: add a regression test, update this document and the runbook, publish a transparency note where appropriate.

## Reporting a vulnerability

For the demo, open a private issue with the repository owner. Do not include real personal data or precise locations in a report. A production deployment must publish a security contact, PGP key and coordinated-disclosure window.
