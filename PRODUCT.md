# Product

<!-- impeccable:product-schema 1 -->

## Platform

web

## Stack

Delegated from the SPEC.md recommendation: Next.js App Router + TypeScript + Tailwind CSS + Leaflet for the responsive web client; FastAPI + PostgreSQL/PostGIS + Redis/Arq for the API, with an optional Kotlin/Compose Android client in `mobile/android`. The stack was already fixed by the brief, so no separate stack interview was run.

## Users

People cycling in Singapore who want one trustworthy place to plan and experience four kinds of ride:

- **Heritage riders and visitors** following sourced neighbourhood stories, often at a slow pace and with mixed confidence on shared streets.
- **Nature observers and curious residents** using low-pressure rides to stop, watch and record what they see without exposing sensitive wildlife.
- **Photo riders** planning a viewpoint sequence around available time and daylight, often carrying or towing camera gear.
- **Social riders and ride leaders** looking for compatible company by experience, pace preference, break frequency, group format, interests and access needs rather than speed alone.

Secondary users are content editors, moderators, administrators and local partners who review routes, sources, observations and safety reports.

## Product Purpose

RideScapes combines heritage storytelling, nature observation, photo planning and social ride matching on one platform built on Singapore's mapped cycling network. It exists to make a ride easier to review, understand and share without pretending that mapped geometry is a safety guarantee. Success means a rider can see what is known, what is observed, what is estimated and what still needs review before leaving, and can complete a ride without using a screen while moving.

## Positioning

RideScapes is **evidence-first cycling**: every route, stop, observation and ride card distinguishes official mapped data, verified connectors, user observations and product estimates, and every heritage claim carries a dated source list. Public locations stay approximate, sensitive wildlife stays protected, and audio only unlocks when the rider is stopped at a designated stop. A neighbouring app could copy a route list; it could not truthfully copy the provenance model or the refusal to label routes safe.

## Operating Context

- Singapore's weather is hot, bright and wet; a phone is often reviewed in daylight before departure, not stared at while riding.
- The primary geographic foundation is the LTA/Town Council Cycling Path Network, but it is a symbolic line representation, not a verified rideable route. Park connectors, OSM features, OneMap geocoding and NEA forecasts are separate sources with separate limitations.
- Heritage content is curated from NHB Roots, URA conservation material and other cited sources. Nature content follows NParks guidance. Photo content carries venue, drone, tripod and trespass notes. Social rides carry leader checklists and participant expectations.
- The app has no proprietary map dependency; the default is OpenStreetMap-compatible tiles behind a provider abstraction.
- Demo data is clearly labelled `demo_fixture`; it must never be mistaken for an official trail, a field-verified route card or a complete lamp inventory.

## Capabilities and Constraints

- Responsive web app with Home, Map Explorer, Route Planner, Route Detail, Active Ride, Heritage Story Player, Nature Observation, Photo Itinerary, Social Discovery, Ride Leader Console, Profile/Privacy and Admin dashboard.
- REST API under `/api/v1` with OpenAPI documentation; PostgreSQL 16 + PostGIS; Redis + Arq background jobs; S3-compatible media abstraction with local dev storage.
- Four evidence categories must stay visually and textually distinct: official mapped geometry, verified access/connectors, user observations, product estimates. Planning layers stay separate from the operational network.
- Never label a route "safe", "fully accessible", "child-safe" or "well lit" without dated, independently verified evidence. Lamps support "mapped-lamp proximity coverage" only, never "lighting coverage".
- Navigation is for review before departure; the active ride is minimal and glanceable; audio and narrative require an explicit stop.
- Consent is recorded separately from profile data. Public discovery uses approximate areas; no precise home, workplace, school or live location is public; sensitive wildlife locations are never published.
- The platform supports roles rider, ride leader, content editor, moderator and administrator; reports, blocks, moderation appeals and audit trails are required.
- No screen while riding; no encouragement of speed or racing on shared paths; no unsafe stopping locations or trespass.

## Brand Commitments

- Name: **RideScapes**.
- Place: Singapore, with Singapore English and local place names. The tone is calm, precise, civic and unhurried; never hype, gamification, leaderboard culture or speed shaming.
- The brief's product principles are binding: evidence categories stay distinct; privacy and consent are visible; heritage sources are cited; sensitive wildlife is protected.
- No fabricated data availability. When an official dataset is unavailable, the product says so and offers a labelled manual-curation or user-contribution workflow.

## Evidence on Hand

- Archived, provenance-tracked demo snapshots in `backend/data/fixtures/`: LTA Cycling Path Network (full 8,523-feature snapshot, 2026-07-14), HDB under-construction paths (2026-09-04), and a size-reduced lamp clip explicitly marked incomplete.
- Curated heritage content with stop-level NHB Roots / URA sources; NParks guidance for nature; CAAS, LTA and venue guidance for photo stops.
- Generated demo illustrations and synthetic narration, labelled CC BY 4.0 and explicitly not photographs or human narration.
- Seeded vertical slices: one heritage route, one nature route, one photo itinerary, one hosted social ride, a moderated report, and a route with an unverified connector.
- Absent and must not be fabricated: real user scale, partner logos, testimonials, live trail verification, venue-specific legal permissions, complete lamp coverage, or official endorsement.

## Product Principles

1. **Evidence before assurance.** Show the source category, version and limitation; never convert absence of evidence into a positive claim.
2. **Stop before story.** The ride screen is for moving; narrative, photography and observation happen after an explicit stop.
3. **Approximate in public, precise only with consent.** Public maps show areas; private data stays private; sensitive wildlife stays protected.
4. **One platform, four experiences.** Heritage, nature, photo and social rides share the network, evidence model and privacy controls rather than becoming four disconnected apps.
5. **Make the next safe action obvious.** Review, dismount, give way, leave the path, ask for consent — the interface names the action, not a vague reassurance.

## Accessibility & Inclusion

Target WCAG 2.2 AA for the web app: keyboard-operable controls, visible focus, text contrast at least 4.5:1 for body copy, no colour-only evidence encoding, reduced-motion support, transcripts for audio, captions/alt text for imagery, touch targets of at least 44px, and plain-language error recovery. Rider preferences include accessibility needs and the social flow must let people state access requirements without exposing private details. The Android architecture documents permission denial, one-time grants and revocation handling.
