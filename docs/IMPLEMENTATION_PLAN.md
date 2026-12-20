# Prioritised implementation plan

The delivered build is a working vertical slice for all four experiences. This plan records the order of work, what is complete, and what must happen before a production launch.

## P0 — Trust boundary and data provenance (complete)

- [x] PostgreSQL/PostGIS schema with separate source geometry, cleaned geometry, versions and evidence status.
- [x] Provenance-tracked ingestion for LTA cycling paths, HDB under-construction paths, lamp posts and OSM supplements, with dry-run and validation errors.
- [x] Eight official NParks reference layers (parks/reserves, tracks, playgardens, community gardens, heritage road buffers, tree conservation areas, coastal/marine habitat, heritage trees) with versioned snapshots, source/display geometry separation, map layers and a dedicated catalogue API. Park Connector Loop and NParks drone-prohibited areas keep their dedicated layers.
- [x] Six evidence categories represented in API, UI and content policy.
- [x] Public-copy guard rejecting “safe route”, “fully accessible”, “child-safe”, “well lit” and lighting-coverage claims.
- [x] Map explorer with viewport queries, per-layer truncation and planning layers kept separate.
- [x] Explainable route planner that refuses unmapped/disconnected routes and reports crossing counts as unavailable.

## P1 — Safe journeys and privacy (complete for the demo)

- [x] Heritage stop sequence with source lists, factual/interpretive separation, offline package and stop-gated audio.
- [x] Nature observation flow with private-by-default recording, consent, moderation, approximate publication and 500 m sensitive precision.
- [x] Photo itinerary with separate ride line/photo point, sun/azimuth estimates, arrival window and permission attestation before publishing.
- [x] Social rides with leader checks, request/approval flow, exact-point withholding, private chat, blocks, consent-gated sharing and leader checklist.
- [x] Reports, moderation queue, actions, appeals and append-only audit.
- [x] Profile consent centre, data export, location-history deletion, account deletion request and blocking.
- [x] Active ride/focus mode with no turn-by-turn navigation, no speed target and no narrative while moving.

## P2 — Accessibility, mobile and operations (source complete; verification ongoing)

- [x] Responsive web shell with keyboard focus, 44px touch targets, reduced-motion support and evidence labels that do not rely on colour.
- [x] Vitest domain/component tests and Playwright primary journeys.
- [x] Axe WCAG 2.2 AA checks for home, heritage, login, planner and map explorer; contrast fix applied to the ochre chip.
- [x] Kotlin/Compose Android module structure for permissions, foreground location, notifications, geofencing, camera, offline cache and secure token storage.
- [x] Docker Compose, Alembic, seed job, Makefile, CI workflow, k6 load-test scenario and operational runbook.
- [ ] Compile and sign the Android APK on a machine with the Android SDK; run Robolectric/Compose permission-flow tests on device/emulator.
- [ ] Run axe across authenticated member/admin pages with seeded sessions, not only public pages.
- [ ] Verify the standalone Docker build and the Compose stack on a clean host.

## P3 — Production hardening (not done in this demo)

1. **Live data operations.** Schedule imports, alert on stale versions/checksum changes, monitor completeness and record manual corrections as new versions.
2. **Media pipeline.** Replace the local scanner skip with ClamAV or a managed scanning service, add image moderation and S3 lifecycle rules.
3. **Notifications.** Add transactional email/push providers, unsubscribe handling and delivery retries; current notifications are in-app records.
4. **Session and abuse protection.** Route rate limits through Redis in all environments, add login throttling per account/IP, token binding telemetry and suspicious-reuse alerts.
5. **Moderation staffing.** Define SLAs, reviewer independence for appeals, escalation policy and transparency reporting.
6. **Accessibility research.** Test with screen readers (NVDA/VoiceOver), keyboard-only riders and low-vision users; verify map controls and dynamic announcements.
7. **Load and capacity.** Execute k6 against staging, record p95/p99, add query-plan checks for large bboxes, cache tile-less layer counts and set per-layer limits.
8. **Backup and recovery.** Automate PostGIS backups, test point-in-time recovery, document media restore and key rotation.
9. **Legal review.** Confirm dataset licence obligations, tile-provider terms, photo-permission wording and privacy notices for each jurisdiction of operation.
10. **Field validation.** The platform must never claim a path is rideable, accessible or lit without dated field evidence. Establish an editor-reviewed field-check programme before any such claim is considered.

## Delivery sequence used

1. Schema, enums, provenance and ingest.
2. Auth, consent, privacy primitives.
3. Map/route/evidence model and planner.
4. Heritage, nature, photo and social vertical slices.
5. Moderation, admin, export/deletion.
6. Responsive shell, evidence vocabulary, accessibility.
7. Tests, Docker, documentation, Android architecture.

## Definition of done for a future change

- Evidence category and limitation are visible wherever the data appears.
- No unsupported safety/accessibility/lighting claim in public copy; content-policy test passes.
- Exact locations remain private unless the actor has explicit ownership/moderation rights and consent where required.
- A new API route has an integration test and appears in `docs/openapi.json`.
- Keyboard, screen-reader labels and 4.5:1 contrast hold for the affected page.
- Migration is reversible or has a documented forward-fix; audit behaviour is preserved.
- Runbook/README updated when an operational step changes.
