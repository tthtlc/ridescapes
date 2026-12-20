# Database schema

PostgreSQL 16 with PostGIS 3.4. All geometry columns are SRID 4326. Application tables use UUID primary keys, `created_at`/`updated_at` timestamps and soft deletion where content is user-visible. Enums are stored as constrained `VARCHAR` (not native PostgreSQL enums) so migrations and exports remain explicit.

Schema source of truth: `backend/app/models/*.py`; migrations: `backend/alembic/versions/`. Test databases are created from SQLAlchemy metadata; production uses Alembic only.

## Core relationships

```mermaid
erDiagram
  users ||--o| profiles : has
  users ||--o| rider_preferences : has
  users ||--o{ consent_records : records
  users ||--o{ refresh_tokens : sessions
  users ||--o{ user_blocks : blocks
  users ||--o{ saved_places : saves

  data_sources ||--o{ cycling_path_versions : versions
  cycling_path_versions ||--o{ cycling_path_segments : contains
  data_sources ||--o{ park_connector_versions : versions
  park_connector_versions ||--o{ park_connector_segments : contains
  data_sources ||--o{ nparks_reference_versions : versions
  nparks_reference_versions ||--o{ nparks_reference_features : contains
  data_sources ||--o{ lamp_posts : publishes
  data_sources ||--o{ planned_paths : publishes
  data_sources ||--o{ map_layers : describes
  data_sources ||--o{ uav_zone_versions : versions
  uav_zone_versions ||--o{ uav_flying_zones : contains
  uav_flying_zones ||--o{ uav_zone_access_routes : access
  routes ||--o{ uav_zone_access_routes : linked

  routes ||--o{ route_versions : snapshots
  routes ||--o{ route_sections : sections
  routes ||--o{ route_stops : stops
  routes ||--o{ route_evidence : evidence
  routes ||--o| elevation_profiles : elevation
  routes ||--o| heritage_stories : story
  routes ||--o{ heritage_stops : heritage
  routes ||--o{ nature_stops : nature
  routes ||--o{ social_rides : hosted_on

  route_stops ||--o| heritage_stops : detail
  route_stops ||--o| nature_stops : detail
  viewpoints ||--o{ photo_itinerary_stops : selected
  photo_itineraries ||--o{ photo_itinerary_stops : sequence

  social_rides ||--o{ ride_participants : has
  social_rides ||--o{ social_ride_messages : chat
  social_rides ||--o{ ride_location_shares : sharing
  users ||--o{ ride_leaders : profile
  social_rides ||--o| leader_checklists : checklist

  reports ||--o{ report_status_history : history
  report_categories ||--o{ reports : classifies
  nature_observations ||--o{ moderation_actions : moderated_by
  moderation_actions ||--o{ moderation_appeals : appealed_by
  audit_events }o--|| users : actor
```

## Tables by domain

### Identity and privacy

| Table | Purpose / key constraints |
| --- | --- |
| `users` | Email unique, role (`rider`, `ride_leader`, `content_editor`, `moderator`, `admin`), active/soft-delete, last login, last authenticated-request activity (indexed, admin views only). |
| `profiles` | One row per user. Approximate home/public areas only; public profile flag; emergency contact is private and consent-gated. |
| `rider_preferences` | Pace, experience, distance range (check constraint min <= max), interests, access needs. |
| `consent_records` | Append-only consent history with type, version, grant/revoke timestamps, context and hashed IP. Indexed by user/type/created. |
| `refresh_tokens` | SHA-256 hash unique, family ID, expiry, revocation, replacement link. Reuse revokes the family. |
| `oauth_identities` | Unique `(provider, subject)`; links external identity to a user. |
| `user_blocks` | Unique pair, self-block check. Both directions are enforced in social visibility checks. |
| `notifications` | In-app/other channel, read state, JSON data. |
| `location_records` | Opt-in foreground ride history, GiST point index, `expires_at` retention. Browser sessions do not write here. |
| `saved_places` | Private map bookmarks: user FK (cascade), name/note, lat/lng range checks, optional source layer/feature/URL and evidence category/status. Indexed by user/created; no public or social visibility path. |

### Official network and provenance

| Table | Purpose / key constraints |
| --- | --- |
| `data_sources` | Publisher, dataset ID, licence, attribution, limitations, official flag. |
| `data_import_jobs` | Adapter, status, counts, validation errors, checksum, provenance, trigger. |
| `cycling_path_versions` | Immutable version per source; unique `(data_source_id, version_label)`; checksum; active status. |
| `cycling_path_segments` | Source and cleaned geometry retained separately; GiST indexes on both; unique `(version_id, source_objectid)`; operational flag. |
| `park_connector_versions` | Immutable NParks Park Connector Loop version; unique `(data_source_id, version_label)`; checksum; active status. |
| `park_connector_segments` | Source and cleaned park-connector geometry retained separately; park and loop attributes preserved; GiST indexes on both; unique `(version_id, source_objectid)`. Display-only, never loaded into the routing graph. |
| `nparks_reference_versions` | Immutable snapshot of one of eight official NParks reference datasets; dataset kind, version label, checksum, retrieval time, status and provenance; unique `(data_source_id, version_label)`. |
| `nparks_reference_features` | One mapped park/garden/tree/habitat polygon or track row: dataset kind, source record id, name, normalized attributes (park, road, habitat, region, path width, walking/cycling/wheeling/PMD flags, nature-reserve flag, NParks link), label point, source and validated display geometry, source attributes. Unique `(version_id, source_record_id)`; GiST indexes on both geometries. MultiLineString parts are separate LineString rows. Reference only; never routed. |
| `verified_connectors` | Dated access link with evidence URL/notes, status, GiST geometry. |
| `lamp_posts` | Source-specific rows, variant (`lta`/`osm`), unique source record, GiST point. Never merged across providers. |
| `planned_paths` | Separate layer type and planning geometry. Never routed over. |
| `map_layers` | Public layer catalogue, source category, display order, style metadata. |
| `bicycle_parking` | Mapped rack points with capacity, rack type, shelter indicator, evidence status and optional source provenance (`data_source_id`, `source_record_id`, source attributes, version). Unique `(data_source_id, source_record_id)`; GiST point index. Capacity is not live availability. |
| `uav_zone_versions` | Immutable UAV-zone snapshot per publisher; unique `(data_source_id, version_label)`; checksum, retrieval time, status and provenance. |
| `uav_flying_zones` | One mapped airspace zone: kind (`open_uafa`, `community_uafa`, `aerodrome_proximity`, prohibited/restricted/danger/protected/NParks/TRA), restriction status, authority, altitude limit, effective window, label point, source and validated geometry stored separately, source attributes. Unique `(version_id, source_record_id)`; GiST indexes on both geometries. Never routed over and never treated as a permit. |
| `uav_zone_access_routes` | Link from a zone to a published `routes` row plus landmark name/kind/point/pass. Distance, duration range, generator, generation time and evidence status. Unique `(zone_id, route_id)`. |
| `access_points`, `amenities` | Supporting map features with evidence status; no safety inference. |

### Routes and evidence

| Table | Purpose / key constraints |
| --- | --- |
| `route_templates` | Optional editorial template; slug unique. |
| `routes` | Canonical route record: kind, status, geometry, start/end, immutable `route_version_id`, current version fields, distance, duration range, evidence summary. GiST indexes on line and start. |
| `route_versions` | Immutable snapshots; unique `(route_id, version_number)`. |
| `route_variants` | Alternative geometry with provenance JSON. |
| `route_sections` | Sequence unique per route; section kind; source category/status; `unverified`; lighting proximity JSON; GiST geometry. |
| `route_stops` | Sequence unique per route; kind; safe-stop flag; separate `location` and `ride_line_point`; sensitivity/public-location flags; GiST point. |
| `route_evidence` | Category/status/title/source/dataset version/observed/verified dates/limitations. |
| `elevation_profiles` | One cached profile per route + geometry hash + DEM version + spacing; compressed profile blob; confidence/limitations. |
| `route_review_notes` | Editorial review trail. |

### Experiences

| Table | Purpose / key constraints |
| --- | --- |
| `heritage_stories` | Factual content, editorial interpretation, transcript, languages, media, review status. |
| `heritage_stops` | One per `route_stop`; source list required before narrative/audio is served; sequence unique per route. |
| `heritage_stop_sources` | Publisher, URL, citation, claim supported, accessed date, primary flag. |
| `heritage_stop_progress` | Unique `(user, stop)`; unlock window, distance, hashed playback token, stopped confirmation, completion. |
| `nature_guidance` | Reviewed observation guidance, publisher/source. |
| `nature_stops` | Stop prompt, habitat, sensitivity, public location flag/label. |
| `observation_categories` | Default sensitivity, review requirement, active flag. |
| `nature_observations` | Exact and approximate points retained separately; precision, consent record, review status, public flag, moderator fields. GiST location index. |
| `viewpoints` | Curated photography point with separate `ride_line_point`, permissions, drone/tripod/trespass/safety notes, source attribution. GiST location. |
| `photo_itineraries` | Owner-private default, route link, geometry, arrival estimate JSON, permission confirmation, published route link. |
| `photo_itinerary_stops` | Unique sequence per itinerary; viewpoint, arrival, dwell, separate riding/photo instructions, sun position/phase, safety prompt. |

### Social rides

| Table | Purpose / key constraints |
| --- | --- |
| `ride_leaders` | One profile per user, verification and moderation summary. |
| `social_rides` | Host/leader, route, approximate meet area and optional exact point, time window, expectations, group size, visibility, status, chat flag. GiST meet area. |
| `ride_participants` | Unique `(ride, user)`; role/status/request message/approval/leave timestamps. |
| `social_ride_messages` | Ride chat, soft delete, moderator review possible. |
| `ride_location_shares` | One per ride/user; consent record required; approximate and precise points; expiry; immediate disable. |
| `leader_checklists` | Six required checks; completed timestamp. |
| `ride_matches` | Preference-based match score/reasons, unique per user/ride. |
| `ride_reports` | Ride-specific report resolved by moderation. |

### Reports, moderation and audit

| Table | Purpose / key constraints |
| --- | --- |
| `report_categories` | Applies-to, default severity, verification requirement. |
| `reports` | Reporter, category, target type/ID, all explicit spatial links, exact and public points, status, severity, verification, resolution, appeal fields. GiST public location. |
| `report_status_history` | Append-only transition history with actor and note. |
| `moderation_actions` | Target type/ID, action, reason/notes, previous/new state, appeal link. |
| `moderation_appeals` | One appeal per action, status, reviewer, resolution note. |
| `audit_events` | Append-only actor/action/entity/before/after/request ID/IP hash. No update path. |

### Media

| Table | Purpose / key constraints |
| --- | --- |
| `media_assets` | Owner, kind, unique storage key, MIME/size/hash, dimensions/duration, licence/attribution/alt text, access policy (`public`, `private`, `stop_unlocked`), scan status, EXIF-stripped flag. |
| `heritage_stories`, `heritage_stops`, `nature_observations`, `viewpoints` | Reference media by FK with `SET NULL` on delete. |

## Indexing and spatial correctness

- Every geometry column is `SRID 4326`; PostGIS transforms only at query edges.
- GiST indexes exist on operational segments, route lines/start, route sections/stops, observed/approximate observation points, report public points, social meet areas, location records, lamps, connectors and both UAV-zone geometry columns.
- Viewport queries filter with `ST_Intersects(geom, ST_MakeEnvelope(...,4326))`; distance filters use `ST_DWithin`.
- Public serialization always selects the approximate/coarse point. Exact fields remain in the database for owner/moderator access and are not selected into public responses.
- Provenance is stored next to geometry rather than reconstructed from labels at read time.

## Migration and retention notes

- `alembic upgrade head` is the only production schema path.
- `CyclingPathVersion` and `route_versions` are immutable snapshots; corrections create new versions rather than mutating history.
- `audit_events` and `consent_records` are append-only. There is no application API to edit them.
- `location_records` should be deleted by an expiring worker after `expires_at`; user deletion is immediate.
- Soft-deleted content remains for moderation/audit integrity; public queries filter `deleted_at IS NULL`.
