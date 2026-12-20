Build a production-quality, privacy-respecting, full-stack cycling application for Singapore called “RideScapes”.

It combines four closely related cycling experiences on one shared platform:

1. Heritage on Two Wheels
   - Curated cycling-based storytelling routes around Singapore neighbourhoods.
   - Themes: architecture, migration, industry, local communities, cultural landmarks, and neighbourhood history.
   - Each route has an itinerary, narrative stops, short and long audio/text versions, images, source attribution, opening hours, and suitable stopping locations.
   - Stories must play only when the rider is stopped at a designated stop.
   - Include a “no screen while riding” mode: show only a minimal route card and next-stop direction, then require an explicit tap to open narrative content.

2. Nature Observation Rides
   - Plan low-pressure rides between approved nature-observation stops.
   - Themes: trees, birds, waterways, urban habitats, parks, and seasonal observations.
   - Include a “stop and observe” workflow: when arriving at a stop, the app pauses navigation, presents an observation prompt, and lets the user record a note, photo, or observation.
   - Do not publish sensitive wildlife locations.
   - Include conservation guidance and park rules.
   - Support an optional citizen-science observation log with explicit consent and clear data-use disclosure.

3. Photo Ride and Viewpoint Planner
   - Build a ride around a sequence of suitable viewpoints and photography stops.
   - Let users select a subject, available time, preferred direction, and desired number of stops.
   - Calculate expected arrival times, sunrise/sunset times, and daylight conditions where available.
   - Separate the riding line from the photography stopping point.
   - Include “do not block path”, “park bicycle safely”, and “do not trespass” prompts at every stop.
   - Let users create a private photo itinerary and optionally publish a curated route with proper photo permissions.

4. Social Ride Matchmaker
   - Match riders by preferred riding experience, not speed alone.
   - Preferences include conversational pace, distance, break frequency, interests, group size, beginner-friendly/no-drop format, route familiarity, and accessibility needs.
   - Support hosted rides with a published route card, meeting point, start time, leader, route description, and participant expectations.
   - Include opt-in affinity groups and private participant communications.
   - Public discovery must use approximate areas only; do not expose participants’ home addresses, live locations, or complete ride histories.
   - Include a moderation workflow for reports, blocked users, and inappropriate content.
   - Include a leader checklist: route reviewed, participant briefing, fallback route, regroup points, emergency contact policy, and consent-based contact details.

## Core product principles

- Build one shared platform with separate user experiences, not four disconnected apps.
- Treat the Singapore Cycling Path Network as the primary geographic foundation, but do not assume every mapped line is a verified, continuously rideable route.
- Clearly distinguish:
  1. Official mapped cycling-path geometry.
  2. Verified access links and connectors.
  3. User-contributed observations.
  4. Product-generated estimates.
- Never label a route “safe”, “fully accessible”, “child-safe”, or “well lit” without dated, independently verified evidence.
- Prefer explainable route results, such as:
  “Most of this route follows mapped cycling paths. Two connecting sections require review. Lighting information is unavailable for the final section.”
- Do not encourage speeding, racing, or high-speed riding on shared paths.
- The app should support considerate path use: give way to pedestrians, slow down near others, observe no-riding signs, and dismount where required.
- Do not allow phone use while riding; navigation must be designed for review before departure and minimal glanceable interaction during a ride.

## Technology requirements

Build:

- A responsive web application.
- A REST API with OpenAPI documentation.
- A PostgreSQL database with PostGIS.
- A background job system for scheduled imports, notifications, and geospatial calculations.
- An optional Android client packaged as an APK.

Recommended stack:

- Backend: Python FastAPI, SQLAlchemy, Pydantic, Alembic, Celery or Arq, Redis.
- Database: PostgreSQL 16+ with PostGIS.
- Frontend: TypeScript, React or Next.js, Tailwind CSS, Leaflet or MapLibre GL JS.
- Mobile: Kotlin + Jetpack Compose Android application, or a cross-platform framework only if it supports the required Android capabilities.
- Authentication: email/password plus OAuth2/OIDC-compatible sign-in; support refresh tokens and secure session handling.
- File storage: S3-compatible object storage for images and audio.
- Observability: structured logs, request IDs, health endpoints, metrics, and error tracking hooks.

Do not use a proprietary map API as a hard dependency. Use OpenStreetMap-compatible tiles by default, with an abstraction layer that can support alternate tile providers.

## Data model

Create a versioned geospatial data model with these core entities:

- users
- profiles
- rider_preferences
- cycling_path_segments
- cycling_path_versions
- verified_connectors
- route_templates
- routes
- route_variants
- route_stops
- route_sections
- route_evidence
- heritage_stories
- heritage_stops
- nature_observations
- observation_categories
- viewpoints
- photo_itineraries
- social_rides
- ride_participants
- ride_leaders
- ride_reports
- reports
- report_categories
- report_status_history
- amenities
- bicycle_parking
- access_points
- elevation_profiles
- map_layers
- data_sources
- data_import_jobs
- consent_records
- moderation_actions
- audit_events
- notifications
- media_assets

Important requirements:

- Store the original source geometry, source dataset ID, ingestion date, source version, and provenance for every imported feature.
- Preserve source attributes; do not overwrite them.
- Store derived geometries separately from source geometry.
- Use PostGIS spatial indexes.
- Use versioned datasets so an application feature can state which dataset version it used.
- Every route must retain a route-version ID and a list of evidence sources.
- Every user-generated report must be linked to a path section, route section, stop, or point of interest.
- Store consent separately from user profile data.
- Implement soft deletion and audit trails for moderation-sensitive records.

## Singapore data integration

Integrate the following official datasets, with a pluggable ingestion architecture:

1. Cycling Path Network (GEOJSON), LTA
   - Dataset ID: d_8f468b25193f64be8a16fa7d8f60f553
   - Source: https://data.gov.sg/datasets/d_8f468b25193f64be8a16fa7d8f60f553/view
   - Use as the primary symbolic line representation of cycling paths from LTA and Town Council.
   - Preserve source fields including OBJECTID_1, CYL_PATH, AGENCY_MAINT, FMEL_UPD_D, and SHAPE_1.LEN where present.
   - Do not treat the absence of an attribute as proof that the attribute is false or unavailable.

2. LTA Lamp Post
   - Dataset ID: d_ca109de3e83efdd9a10bc5f3dda70a98
   - Source: https://data.gov.sg/datasets/d_ca109de3e83efdd9a10bc5f3dda70a98/view
   - Use as a point layer of mapped lighting-asset locations.
   - Use it only for a “mapped lamp nearby” indicator, not as proof that a path is illuminated or safe at night.
   - Calculate proximity coverage using multiple radii, such as 10 m, 20 m, and 30 m.
   - Do not call the result “lighting coverage”; call it “mapped-lamp proximity coverage”.

3. HDB Cycling Paths Under-Construction (GEOJSON)
   - Source: https://data.gov.sg/datasets/d_9e363d0eb7910dc7f53c44e4fe654586/view
   - Keep this separate from the operational cycling network.
   - Display it only as planned or under-construction infrastructure, never as a currently rideable route.

4. URA Master Plan cycling-network planning layer
   - Use as indicative planned infrastructure.
   - Keep it separate from the operational network and clearly label it as planning information.

5. OpenStreetMap
   - Use for basemap rendering, POIs, paths, parks, viewpoints, amenities, and supplementary path information.
   - Use tags such as highway=street_lamp, lit=yes, lit=no, tourism=viewpoint, leisure=park, and amenity=* where relevant.
   - Treat missing OSM tags as unknown, not negative.
   - Do not merge OSM and official lamp data without de-duplication rules.

6. OneMap Singapore
   - Use for geocoding, reverse geocoding, place search, and address/planning-area context where appropriate.
   - Respect API terms, rate limits, and attribution requirements.

7. NEA / data.gov.sg weather data
   - Use for optional weather-aware planning.
   - Clearly distinguish forecasts from observations.
   - Do not claim precise street-level weather prediction.

## Additional datasets required

For each of the four applications, identify and implement an ingestion or manual-curation workflow for the following additional datasets. If an official open dataset is unavailable, create a moderated content-management workflow with clear provenance and review status.

### Heritage on Two Wheels

Required additional data:

- Heritage sites, monuments, conservation areas, museums, cultural landmarks, and historical markers.
- Neighbourhood histories and storytelling content.
- Licensed or public-domain images and audio.
- Opening hours, admission requirements, accessibility information, and bicycle parking.
- Verified stopping locations and route-access points.
- Source citations for every historical claim.
- Content-review status and publication date.

Implementation requirements:

- Every narrative stop must include a source list.
- Do not generate unsourced historical claims.
- Separate factual content from editorial interpretation.
- Support multiple languages and accessibility-friendly transcripts.
- Support audio playback only when stopped.

### Nature Observation Rides

Required additional data:

- Parks, nature reserves, park connectors, trails, boardwalks, and permitted cycling routes.
- Rules on cycling access, no-riding areas, dismount zones, and trail restrictions.
- Observation categories and species or habitat information.
- Seasonal information, such as flowering periods, bird activity, and tide-related observations where relevant.
- Verified viewpoints, interpretation boards, shelters, toilets, drinking water, and bicycle parking.
- Conservation guidance and responsible wildlife-viewing rules.
- Sensitive-location protection rules.

Implementation requirements:

- Never publish exact locations for sensitive wildlife, nests, roosts, or protected species.
- Use approximate zones or delayed publication for sensitive observations.
- Require a moderation queue for public observations.
- Distinguish “observed by user”, “verified by reviewer”, and “not reviewed”.
- Encourage users to stop and observe rather than ride while looking at wildlife.

### Photo Ride and Viewpoint Planner

Required additional data:

- Curated viewpoints and scenic locations.
- Access hours, entrance locations, and bicycle parking.
- Sunrise, sunset, golden hour, blue hour, and moon phase information.
- Sun position and shadow calculations.
- Weather and visibility information.
- Photography permissions, no-drone rules, no-tripod rules, and private-property restrictions.
- Image licensing and attribution for published route imagery.

Implementation requirements:

- Separate the riding line from the photography stopping point.
- Provide a “stop first, then photograph” workflow.
- Do not encourage stopping in traffic lanes, on narrow paths, or in unsafe locations.
- Require users to confirm that published photos have appropriate permissions.
- Include a route preview that shows arrival-time estimates and daylight conditions.

### Social Ride Matchmaker

Required additional data:

- Verified meeting places, cafés, community spaces, bicycle parking, and public facilities.
- Route cards, route variants, regroup points, and fallback routes.
- Ride-leader profiles and moderation history.
- Group-riding rules and participant expectations.
- Accessibility requirements and rider-support needs.
- Emergency-contact policies and consent-based contact sharing.
- Local cycling rules and code-of-conduct content.

Implementation requirements:

- Public discovery must not expose home or workplace locations.
- Use approximate meeting areas until a user joins a ride.
- Require explicit consent before sharing a live location with another participant.
- Provide a “leave ride” and “hide my location” control that is always accessible.
- Do not use speed as a public ranking metric.
- Support hosted beginner rides and no-drop formats.
- Provide route review and safety briefing tools for ride leaders.

## Elevation, contours, and terrain

Implement a terrain layer that is useful but honest about its limitations.

### Required terrain features

- Elevation sampling along routes.
- Elevation profile chart.
- Cumulative ascent and descent.
- Maximum sustained gradient.
- Steepness classification.
- Turnaround-point identification.
- “Avoid steep climbs” route preference.
- Terrain-aware route comparison.
- Elevation-aware estimated arrival time, with uncertainty.
- Display contours as an optional map layer.
- Display hillshade as an optional map layer.
- Allow users to inspect elevation at a selected point.

### Terrain data sources

Use a pluggable elevation provider architecture with these options:

- Local Digital Elevation Model (DEM) tiles or raster files.
- SRTM 1-arc-second data, approximately 30 m horizontal resolution.
- SRTM 3-arc-second data, approximately 90 m horizontal resolution.
- ASTER GDEM, approximately 30 m horizontal resolution.
- GeoNames elevation API for a simple fallback, noting its SRTM1 sample area is approximately 30 m by 30 m and SRTM3 is approximately 90 m by 90 m.
- A higher-resolution local DEM if a licensed source is available.

GeoNames documents SRTM1 as approximately 30 m by 30 m and SRTM3 as approximately 90 m by 90 m; its elevation service returns a single elevation value for a requested latitude and longitude. [62]

### Important terrain limitations

- DEM elevation is surface elevation, not necessarily the elevation of a bridge, underpass, elevated cycling path, or road flyover.
- Do not infer a bridge deck, underpass, or elevated path elevation directly from a coarse DEM.
- Treat elevation estimates as approximate.
- Show confidence and source resolution.
- Do not use terrain data to make safety claims.
- Do not use DEM-derived gradients as a substitute for on-site slope measurement where accessibility or route suitability matters.
- For Singapore’s relatively small elevation differences, avoid overinterpreting minor elevation changes caused by DEM noise, buildings, bridges, or interpolation.

### Elevation API design

Implement these endpoints:

GET /api/v1/elevation?lat=...&lng=...
GET /api/v1/elevation/profile?route_id=...&sample_spacing_m=...
GET /api/v1/elevation/contours?bbox=...&interval_m=...
GET /api/v1/elevation/hillshade?bbox=...&azimuth=...&altitude=...
POST /api/v1/routes/elevation-preview

Requirements:

- Cache elevation results by DEM tile and coordinate precision.
- Use bilinear interpolation where appropriate.
- Return source, resolution, sample date, and confidence.
- Return `null` or an explicit `no_data` value for invalid locations.
- Do not silently interpolate across water bodies or invalid DEM cells.
- Store route elevation profiles in a compact binary or compressed JSON format.
- Recalculate only when route geometry or DEM version changes.

## User location capture

Support two location modes:

### Browser mode

- Use the browser Geolocation API with explicit permission.
- Request coarse location by default.
- Request precise location only for a feature that genuinely requires it.
- Show a persistent, easy-to-understand location-status control.
- Do not continuously track users in the background from a browser.
- Provide a manual location-selection fallback.
- Store only the minimum necessary location data.
- Allow users to delete location history.
- Do not expose precise home or workplace locations to other users.

### Android APK mode

Implement an Android client that can provide stronger location features while respecting Android permission rules.

Required Android capabilities:

- Foreground location capture during an active ride.
- A user-visible foreground-service notification when continuous tracking is active.
- Fused Location Provider integration where available.
- Battery-aware location update strategies.
- Offline route cards and downloadable route packs.
- Background notifications for scheduled rides and ride reminders.
- Optional geofencing for arrival at a route stop, meeting point, or destination.
- Optional activity recognition to improve ride-session detection.
- Camera integration for photo and nature observations.
- Offline media caching for selected routes.
- Background audio controls for heritage stories only when the ride is stopped or explicitly permitted.
- Secure local storage for tokens and sensitive preferences.
- Certificate pinning or equivalent transport-security hardening where appropriate.
- Crash and privacy-safe diagnostics, with user consent.

Android permission requirements:

- Request `ACCESS_COARSE_LOCATION` first for general location features.
- Request `ACCESS_FINE_LOCATION` only when precise navigation or ride recording requires it.
- For a user-initiated continuous ride that must continue after the app leaves the screen, use a foreground service with `foregroundServiceType="location"`.
- Declare `FOREGROUND_SERVICE`, `FOREGROUND_SERVICE_LOCATION`, and `POST_NOTIFICATIONS` as required by the target Android version.
- Do not request `ACCESS_BACKGROUND_LOCATION` unless a feature genuinely requires it.
- If background location is required, request foreground permission first, then request background permission separately.
- On Android 11+, users may grant only one-time foreground location access; handle permission denial and revocation gracefully.
- Use geofencing only where its benefit is clear, and avoid unnecessary persistent background tracking.
- Use `PRIORITY_PASSIVE` or lower-power location modes where high accuracy is not needed; reserve high-accuracy mode for active navigation or ride recording.

Android documentation specifies that foreground location access is needed for a feature used once or for a defined period, while background location access is needed when an app constantly shares location with other users or uses geofencing. [48] Android also requires a separate background-location permission request on Android 10+ and does not allow simultaneous foreground and background permission requests on Android 11+. [50] A location foreground service requires the appropriate manifest declarations and runtime location permission. [53] Geofencing combines current location with proximity to defined locations, using a latitude, longitude, and radius. [55] Android recommends combining geofencing with fused location updates and using activity recognition to request updates only when the user is cycling or riding. [56]

## API specification

Create a versioned REST API under `/api/v1`.

### Authentication and profiles

POST /api/v1/auth/register
POST /api/v1/auth/login
POST /api/v1/auth/refresh
POST /api/v1/auth/logout
GET  /api/v1/me
PATCH /api/v1/me
GET  /api/v1/me/preferences
PATCH /api/v1/me/preferences
GET  /api/v1/me/consents
POST /api/v1/me/consents
DELETE /api/v1/me/location-history

### Cycling network and routes

GET  /api/v1/cycling-paths
GET  /api/v1/cycling-paths/{path_id}
GET  /api/v1/cycling-paths/nearby?lat=...&lng=...&radius_m=...
GET  /api/v1/cycling-paths/{path_id}/evidence
GET  /api/v1/connectors
GET  /api/v1/connectors/{connector_id}
POST /api/v1/routes/preview
POST /api/v1/routes
GET  /api/v1/routes/{route_id}
GET  /api/v1/routes/{route_id}/gpx
GET  /api/v1/routes/{route_id}/geojson
GET  /api/v1/routes/{route_id}/elevation
GET  /api/v1/routes/{route_id}/lighting-evidence
GET  /api/v1/routes/{route_id}/weather-preview
GET  /api/v1/routes/{route_id}/stops
GET  /api/v1/routes/{route_id}/variants

Route preview must return:

- Geometry.
- Estimated distance.
- Estimated duration range.
- Mapped cycling-path coverage.
- Unverified connector count.
- Crossing count where available.
- Elevation profile.
- Terrain indicators.
- Lighting-evidence summary.
- Weather preview where available.
- Explicit uncertainty and evidence-status fields.

### Heritage

GET  /api/v1/heritage/themes
GET  /api/v1/heritage/routes
GET  /api/v1/heritage/routes/{route_id}
GET  /api/v1/heritage/routes/{route_id}/stops
GET  /api/v1/heritage/stops/{stop_id}
GET  /api/v1/heritage/stops/{stop_id}/media
POST /api/v1/heritage/stops/{stop_id}/progress
GET  /api/v1/heritage/routes/{route_id}/offline-package

### Nature observation

GET  /api/v1/nature/themes
GET  /api/v1/nature/routes
GET  /api/v1/nature/routes/{route_id}
GET  /api/v1/nature/stops/{stop_id}
GET  /api/v1/nature/observation-categories
POST /api/v1/nature/observations
GET  /api/v1/nature/observations
PATCH /api/v1/nature/observations/{observation_id}
POST /api/v1/nature/observations/{observation_id}/report
GET  /api/v1/nature/observations/{observation_id}/moderation-status

### Photo rides

GET  /api/v1/photo/themes
GET  /api/v1/photo/viewpoints
GET  /api/v1/photo/viewpoints/{viewpoint_id}
POST /api/v1/photo/itineraries
GET  /api/v1/photo/itineraries/{itinerary_id}
PATCH /api/v1/photo/itineraries/{itinerary_id}
POST /api/v1/photo/itineraries/{itinerary_id}/publish
GET  /api/v1/photo/itineraries/{itinerary_id}/sun-conditions
GET  /api/v1/photo/itineraries/{itinerary_id}/weather-preview

### Social rides

GET  /api/v1/social/rides
POST /api/v1/social/rides
GET  /api/v1/social/rides/{ride_id}
PATCH /api/v1/social/rides/{ride_id}
POST /api/v1/social/rides/{ride_id}/join
POST /api/v1/social/rides/{ride_id}/leave
GET  /api/v1/social/rides/{ride_id}/participants
POST /api/v1/social/rides/{ride_id}/messages
GET  /api/v1/social/rides/{ride_id}/messages
POST /api/v1/social/rides/{ride_id}/location-share
DELETE /api/v1/social/rides/{ride_id}/location-share
POST /api/v1/social/rides/{ride_id}/reports
POST /api/v1/social/rides/{ride_id}/leader-checklist
GET  /api/v1/social/matches
POST /api/v1/social/matches/refresh

### Reports and moderation

POST /api/v1/reports
GET  /api/v1/reports
GET  /api/v1/reports/{report_id}
PATCH /api/v1/reports/{report_id}
POST /api/v1/reports/{report_id}/verify
POST /api/v1/reports/{report_id}/resolve
GET  /api/v1/moderation/queue
POST /api/v1/moderation/actions

## Frontend experience

Build these primary screens:

1. Home
   - Choose Heritage, Nature, Photo, or Social Ride.
   - Show nearby curated routes, weather preview, and route-evidence status.

2. Map Explorer
   - Toggle cycling paths, planned paths, parks, heritage stops, viewpoints, lamp posts, and user reports.
   - Show a legend that distinguishes official data, verified data, user observations, and estimates.
   - Support clustering and viewport-based loading.

3. Route Planner
   - Set start point, destination or loop preference, duration, distance, rider preferences, and accessibility needs.
   - Show route alternatives with transparent trade-offs.
   - Display elevation profile, terrain, lighting evidence, and unverified connectors.

4. Route Detail
   - Show turn-by-turn preview, stops, elevation chart, evidence, photos, audio, and downloadable offline package.
   - Include a “review before departure” state.

5. Active Ride
   - Minimal, glanceable interface.
   - Show next stop, distance, direction, and a large “I have arrived” control.
   - Do not encourage interaction while moving.
   - Automatically pause navigation at stops.

6. Heritage Story Player
   - Show stop narrative, images, audio, transcript, and source citations.
   - Require an explicit tap to begin playback.

7. Nature Observation
   - Show observation prompts, conservation guidance, and a private or moderated observation form.
   - Support photo capture and offline drafts.

8. Photo Itinerary
   - Show viewpoint sequence, arrival-time estimate, sun position, and “stop and photograph” prompts.
   - Separate riding directions from photography instructions.

9. Social Ride Discovery
   - Show approximate areas, ride descriptions, host, route preview, and participant expectations.
   - Do not show participant home locations or live positions before consent.

10. Ride Leader Console
   - Create ride variants, assign leaders, set regroup points, publish route cards, and track safety checklist completion.

11. Profile and Privacy
   - Show location permissions, consents, data exports, deletion requests, blocked users, and moderation history.

## Security, privacy, and moderation

Implement:

- Role-based access control: rider, ride leader, content editor, moderator, and administrator.
- Input validation and schema validation for every endpoint.
- Rate limiting and abuse protection.
- CSRF protection for browser sessions.
- Secure password storage.
- Refresh-token rotation.
- Signed URLs for private media.
- Virus/malware scanning hooks for uploaded media.
- Image EXIF stripping by default.
- Explicit consent for location sharing, notifications, public profiles, and observation publication.
- Data-retention rules for location traces and ride recordings.
- Right to export and delete personal data.
- Audit logs for moderation and administrative actions.
- No public exposure of precise home, workplace, school, or live locations.
- Do not publish sensitive wildlife locations.
- Do not allow harassment, doxxing, or unsafe group-ride promotion.
- Include a report, block, and appeal workflow.

## Testing and quality

Generate:

- Unit tests for domain logic.
- Integration tests for API endpoints.
- PostGIS spatial-query tests.
- Route-generation tests.
- Elevation-profile tests.
- Permission and consent tests.
- Moderation workflow tests.
- Frontend component tests.
- End-to-end tests for the primary user journeys.
- Load tests for map and route endpoints.
- Accessibility tests.
- Mobile permission-flow tests.

Use seeded test data for:

- A small set of cycling-path segments.
- A few lamp posts.
- A heritage route.
- A nature route.
- A photo itinerary.
- A hosted social ride.
- A moderated report.
- A route with an unverified connector.

## Deliverables

Generate:

1. Repository structure.
2. Docker Compose development environment.
3. PostgreSQL/PostGIS schema and migrations.
4. FastAPI backend with OpenAPI documentation.
5. Data-ingestion scripts for the listed Singapore datasets.
6. ETL validation and provenance tracking.
7. Route-generation service.
8. Elevation and contour service.
9. React/Next.js web frontend.
10. Map components with layer controls.
11. Android Kotlin/Compose client or a clearly documented mobile architecture.
12. Android location, foreground-service, notification, camera, offline-cache, and geofencing modules.
13. Admin dashboard for content, routes, reports, and moderation.
14. Seed data and demo fixtures.
15. Test suite.
16. README with local setup, deployment notes, data-source attribution, privacy policy outline, and operational runbook.

Start by producing:

1. A concise architecture diagram.
2. A database schema.
3. An OpenAPI specification.
4. A prioritised implementation plan.
5. A working vertical slice for one curated heritage route, one nature route, one photo itinerary, and one hosted social ride.

Do not fabricate data availability. If a required dataset is unavailable, create a clearly labelled manual-curation or user-contributed workflow instead.

Do not implement unsafe navigation guidance, unsafe stopping locations, or features that encourage device use while riding.
