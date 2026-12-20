# Data sources, ingestion and attribution

RideScapes keeps official, observed, estimated and planning data separate. Ingestion never overwrites source geometry; the original attributes and original geometry are retained next to the cleaned/derived geometry. A dataset version is immutable; a refresh creates a new version.

## Snapshot inventory

| Layer | Dataset | Publisher | Snapshot in repo | Status |
| --- | --- | --- | --- | --- |
| Cycling paths | [Cycling Path Network (GEOJSON)](https://data.gov.sg/datasets/d_8f468b25193f64be8a16fa7d8f60f553/view) | Land Transport Authority | `backend/data/fixtures/lta_cycling_paths_2026-07-14.geojson` (8,523 features) | Official, operational routing layer |
| Park connectors | [Park Connector Loop](https://data.gov.sg/datasets/d_a69ef89737379f231d2ae93fd1c5707f/view) | National Parks Board | `backend/data/fixtures/nparks_park_connector_loop_2026-10-29.geojson` (878 features) | Official indicative network, displayed as its own layer; not routed |
| NParks parks & reserves | [NParks Parks and Nature Reserves](https://data.gov.sg/datasets/d_77d7ec97be83d44f61b85454f844382f/view) | National Parks Board | `nparks_parks_nature_reserves_2026-11-27.geojson` (462 features) | Official indicative managed-area boundaries; reference layer, never routed |
| NParks tracks | [NParks Tracks](https://data.gov.sg/datasets/d_306cc1018cb733346681883ee6d73054/view) | National Parks Board | `nparks_tracks_2026-10-30.geojson` (15,425 features → 23,453 LineString rows) | Official indicative tracks with source access flags; not a field-verified cycling route |
| Nature playgardens | [Nature Playgardens](https://data.gov.sg/datasets/d_0bb9834ae2256f7840bd6cb5129d1113/view) | National Parks Board | `nparks_nature_playgardens_2026-11-11.geojson` (35 features) | Official point locations; check current arrangements |
| Community gardens | [Community in Bloom (CIB)](https://data.gov.sg/datasets/d_f91a8b057cfb2bebf2e531ad8061e1c1/view) | National Parks Board | `nparks_community_gardens_2024-11-21.geojson` (1,772 features) | Indicative access points; a registered garden may not be public |
| Heritage road buffers | [Heritage Road Green Buffers](https://data.gov.sg/datasets/d_9233bdb05de067c3b3db21b836467a6a/view) | National Parks Board | `nparks_heritage_road_green_buffers_2026-10-29.geojson` (5 features) | Indicative buffer extents, not a legal survey |
| Tree conservation | [Tree Conservation Area](https://data.gov.sg/datasets/d_52b9eabe398353bd6acd9aee15b13f72/view) | National Parks Board | `nparks_tree_conservation_areas_2026-10-29.geojson` (2 features) | Indicative gazetted boundaries; check current rules |
| Coastal/marine habitat | [Coastal and Marine Habitat Map 2010/2011](https://data.gov.sg/datasets/d_37d905893542417ee27c2f9153c08330/view) | National Parks Board | `nparks_coastal_marine_habitat_2026-10-29.geojson` (21,916 features) | Historical 2010/2011 baseline; not current extent or public access |
| Heritage trees | [Heritage Trees](https://data.gov.sg/datasets/d_644ff187b6d14d6316f47284a4a6c81f/view) | National Parks Board | `nparks_heritage_trees_2026-10-29.geojson` (255 features) | Official mapped locations; not public access points |
| Under construction | [HDB Cycling Paths Under-Construction (GEOJSON)](https://data.gov.sg/datasets/d_9e363d0eb7910dc7f53c44e4fe654586/view) | Housing & Development Board | `backend/data/fixtures/hdb_under_construction_2026-09-04.geojson` | Planning layer only; never routed |
| Lamps | [LTA Lamp Post](https://data.gov.sg/datasets/d_ca109de3e83efdd9a10bc5f3dda70a98/view) | Land Transport Authority | `lta_lamp_posts_demo_clip_2026-10-06.geojson` (1,130 features) | Demo corridor clip; explicitly incomplete |
| Bicycle parking | [LTA Bicycle Rack (GEOJSON)](https://data.gov.sg/datasets/d_937424cca6d1617288a82a7aeb89f76d/view) | Land Transport Authority | `lta_bicycle_racks_2024-06-06.geojson` (396 features) | Official mapped rack locations; capacity is the source rack count, not live availability |
| UAV flying zones | OneMap Drone Query CAAS/MHA layers, [CAAS AIP ENR 5.5](https://aim-sg.caas.gov.sg/aim-content/uploads/aip/17-SEP-2026/AIP/2026-09-03-000000/pdf/SG-ENR-5.5.pdf), [NParks prohibited drone areas](https://data.gov.sg/datasets/d_15457a8f67905fb6ed890fca2ebac5f7/view) | CAAS, NParks, MHA, SLA | `uav_zones_2026-11-27.geojson` (228 features: 21 CAAS, 41 NParks, 166 MHA) | Point-in-time planning snapshot; not exhaustive, not a permit, OneMap is the authoritative check |
| Place search | OneMap Search API | Singapore Land Authority | Live API | Attribution displayed; no bulk caching |
| Weather | NEA `api.data.gov.sg` environment endpoints | National Environment Agency | Live API with short cache | 2-hour horizon only; future dates unavailable |
| Elevation | OpenTopoData SRTM 30 m | OpenTopoData / NASA SRTM | Live API, or local raster via `rasterio` extra | Surface elevation, not bridge deck/underpass |
| Basemap | OpenStreetMap XYZ tiles | © OpenStreetMap contributors, ODbL | Live tiles / configurable provider | Separate from official geometry; attribution required |
| OSM supplements | Overpass API | OpenStreetMap contributors, ODbL | Optional local/remote import | Supplementary only, source variant `osm` |
| Heritage | NHB Roots, NParks, Wikipedia and other cited sources | Individual publishers | Curated demo content, with expansion route lines generated from OpenStreetMap cycling routing | Every stop requires a source list; route lines remain unverified product estimates |
| Nature | NParks guidance and public conservation material | National Parks Board and cited publishers | Curated demo content | Observation prompts, not a species-ID service |
| Photo | Venue/CAAS/LTA guidance and editorial curation | Various | Curated demo content | Permissions are not legally verified |

Licence for the data.gov.sg snapshots: **Singapore Open Data Licence**. Attribution text and exact retrieval timestamps, source last-updated dates, checksums and modifications are stored in the adjacent `*.provenance.json` files.

## What is deliberately not claimed

- The lamp clip is **not complete**. Absence of a lamp means only that no lamp is mapped in this clip.
- A mapped cycling line is not proof of continuous rideability, access, lighting, traffic conditions or accessibility.
- Crossing counts are not inferred. The planner returns `crossing_count: null` and `crossing_count_status: "not_available_in_source"`.
- No real user scale, partner endorsement, testimonials or legal venue permissions are present.
- The generated demo imagery and synthetic narration are not photographs or human recordings.
- The UAV flying-zone snapshot is **not exhaustive**, **not a permit** and **not legal advice**. A mapped zone does not grant landowner permission; absence of a zone does not mean flying is allowed. Temporary restrictions change; OneMap Drone Query is the authoritative check before every flight.
- Pre-generated UAV access routes are generated once from mapped cycling geometry or a third-party OSM router. They are planning aids, not field-verified route cards or permission to fly at the destination.
- The NParks reference layers are **context, not access permission**. A mapped park boundary, habitat polygon, heritage road buffer or tree location is not an opening-hours, access, safety, condition or cycling-permission statement. NParks track access flags are source attributes that can be incomplete or stale; signage and ground conditions govern. None of these layers is used by the route planner.

## Re-running the demo ingestion

From the repository root, with the backend environment configured:

```bash
cd backend
.venv/bin/python -m app.ingest.cli cycling-paths \
  --file data/fixtures/lta_cycling_paths_2026-07-14.geojson \
  --version lta-2026-07-14

.venv/bin/python -m app.ingest.cli pcn \
  --file data/fixtures/nparks_park_connector_loop_2026-10-29.geojson \
  --version NPARKS-2026-10-29

.venv/bin/python -m app.ingest.cli hdb-under-construction \
  --file data/fixtures/hdb_under_construction_2026-09-04.geojson \
  --version hdb-2026-09-04

.venv/bin/python -m app.ingest.cli lamp-posts \
  --file data/fixtures/lta_lamp_posts_demo_clip_2026-10-06.geojson \
  --version lta-lamps-demo-clip-2026-10-06

.venv/bin/python -m app.ingest.cli bicycle-parking \
  --file data/fixtures/lta_bicycle_racks_2024-06-06.geojson \
  --version lta-bike-racks-2024-06-06

.venv/bin/python -m app.ingest.cli uav-zones \
  --file data/fixtures/uav_zones_2026-11-27.geojson \
  --version UAV-2026-11-27

# Eight official NParks reference layers (one dataset per command)
.venv/bin/python -m app.ingest.cli nparks-reference --dataset parks_and_nature_reserves \
  --file data/fixtures/nparks_parks_nature_reserves_2026-11-27.geojson \
  --version NPARKS-PARKS-AND-NATURE-RESERVES-2026-11-27
.venv/bin/python -m app.ingest.cli nparks-reference --dataset nparks_tracks \
  --file data/fixtures/nparks_tracks_2026-10-30.geojson --version NPARKS-TRACKS-2026-10-30
.venv/bin/python -m app.ingest.cli nparks-reference --dataset nature_playgardens \
  --file data/fixtures/nparks_nature_playgardens_2026-11-11.geojson \
  --version NPARKS-NATURE-PLAYGARDENS-2026-11-11
.venv/bin/python -m app.ingest.cli nparks-reference --dataset community_gardens \
  --file data/fixtures/nparks_community_gardens_2024-11-21.geojson \
  --version NPARKS-COMMUNITY-GARDENS-2024-11-21
.venv/bin/python -m app.ingest.cli nparks-reference --dataset heritage_road_green_buffers \
  --file data/fixtures/nparks_heritage_road_green_buffers_2026-10-29.geojson \
  --version NPARKS-HERITAGE-ROAD-GREEN-BUFFERS-2026-10-29
.venv/bin/python -m app.ingest.cli nparks-reference --dataset coastal_marine_habitat \
  --file data/fixtures/nparks_coastal_marine_habitat_2026-10-29.geojson \
  --version NPARKS-COASTAL-MARINE-HABITAT-2026-10-29
.venv/bin/python -m app.ingest.cli nparks-reference --dataset tree_conservation_areas \
  --file data/fixtures/nparks_tree_conservation_areas_2026-10-29.geojson \
  --version NPARKS-TREE-CONSERVATION-AREAS-2026-10-29
.venv/bin/python -m app.ingest.cli nparks-reference --dataset heritage_trees \
  --file data/fixtures/nparks_heritage_trees_2026-10-29.geojson \
  --version NPARKS-HERITAGE-TREES-2026-10-29
```

The Park Connector Loop and the NParks prohibited drone-area dataset are not imported by
`nparks-reference`: they keep their dedicated `pcn` and `uav-zones` adapters and layers. The NParks
catalogue endpoint reports both alongside the eight reference datasets.

The eight NParks reference layers also have an additive, idempotent seeder that imports every
committed fixture, creates the map-layer catalogue rows and skips unchanged checksums:

```bash
cd backend
.venv/bin/python -m app.seeds.nparks_reference
```

Every adapter supports `--dry-run`. A dry run validates records and prints counts without committing. Use it before any production import.

The full seed performs the same imports and additionally creates the four experience vertical slices:

```bash
cd backend
.venv/bin/python -m app.seeds.seed --reset
```

`--reset` truncates all application tables and regenerates demo media. It is development/demo only.

The UAV layer and its pre-generated access routes have an additive, idempotent seeder that is safe against an existing demo database:

```bash
cd backend
.venv/bin/python -m app.seeds.uav_flying
```

The normalized zone fixture is built from the raw OneMap Drone Query responses, the NParks data.gov.sg GeoJSON and the CAAS AIP ENR 5.5 UAFA coordinates by `scripts/build_uav_fixture.py`. The raw downloads remain outside the repository; the fixture and its `.provenance.json` are committed. Access-route geometry is regenerated with `scripts/build_uav_access_routes.py` and committed as `app/seeds/uav_access_routes_geometry.py`.

## Dated source refresh checklist

1. Download the current dataset from the publisher. Do not scrape around access controls.
2. Check the source's update date and licence. Update the provenance file: retrieval time, source last-updated time, checksum, modifications, attribution.
3. Run the adapter with `--dry-run`. Inspect feature counts, geometry types, validation errors and CRS.
4. Confirm the new version does not silently change public evidence claims. Planning layers stay out of the operational graph.
5. Ingest as a new `version_label`; mark the previous active version inactive only after validation.
6. Verify `/api/v1/map/layers`, `/api/v1/map/features` and `/api/v1/routes/preview` against the new version.
7. Record the import job id, checksum and operator in the runbook/audit trail.

## Reproducibility

`scripts/prepare_fixtures.py` prepares compact fixtures and provenance from downloaded raw data. The raw download directory is not required at runtime and is Git-ignored. Fixture checksums are recorded in provenance JSON and in `cycling_path_versions.checksum` / `data_import_jobs.checksum`.

## Attribution shown to users

- Basemap: © OpenStreetMap contributors (ODbL).
- Cycling and lamp layers: “Contains information from the LTA … dataset, Land Transport Authority, via data.gov.sg.”
- Park connectors: “Contains information from the Park Connector Loop dataset, National Parks Board, via data.gov.sg.”
- NParks reference layers: “Contains information from the [dataset name] dataset, National Parks Board, via data.gov.sg.” The exact dataset attribution is repeated in each layer's catalogue response and feature properties.
- Bicycle parking layer: “Contains information from the LTA Bicycle Rack (GEOJSON) dataset, Land Transport Authority, via data.gov.sg.” Capacity is not live availability.
- Under-construction layer: “Contains information from the HDB Cycling Paths Under-Construction (GEOJSON) dataset, Housing & Development Board, via data.gov.sg.”
- UAV flying zones: “Contains information from the OneMap Drone Query layers published by the Civil Aviation Authority of Singapore and the Ministry of Home Affairs; OneMap © Singapore Land Authority. UAFA boundaries from CAAS AIP ENR 5.5. NParks prohibited-area data via data.gov.sg.” OneMap Drone Query is the authoritative check.
- UAV access routes: landmark coordinates from OpenStreetMap contributors (ODbL); routes generated by the RideScapes planner or BRouter over OpenStreetMap. Attribution is repeated in route evidence.
- OneMap search: “Search by OneMap © Singapore Land Authority.”
- Weather: NEA / data.gov.sg, with forecast validity stated.
- Heritage: per-stop source list with publisher, URL, citation and access date.
- Elevation: provider/dataset/resolution/sample date and confidence in every profile response.

Do not remove attribution when caching or exporting data. Offline packages retain text citations; basemap tiles are not bundled.
