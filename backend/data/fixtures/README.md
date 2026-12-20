# Demo dataset fixtures

These files are archived snapshots of Singapore open data, prepared on 2026-11-22 and 2026-11-27 for
reproducible demo ingestion. Each `.provenance.json` records the dataset ID, publisher, source URL, licence,
retrieval time, checksum and any modification.

- `lta_cycling_paths_2026-07-14.geojson`: full official LTA cycling-path snapshot (8523 features).
- `nparks_park_connector_loop_2026-10-29.geojson`: full official NParks Park Connector Loop
  snapshot (878 features, indicative segments). Display-only; not part of the routing graph.
- `lta_bicycle_racks_2024-06-06.geojson`: full official LTA bicycle-rack snapshot (396 point
  features). Capacity is the source rack count, not live availability.
- `hdb_under_construction_2026-09-04.geojson`: full HDB under-construction snapshot (planning only).
- `lta_lamp_posts_demo_clip_2026-10-06.geojson`: size-reduced clip around the demo routes. This is
  not a complete inventory; absence is not evidence that a lamp does not exist.
- `uav_zones_2026-11-27.geojson`: normalized unmanned-aircraft flying-zone snapshot (228 features:
  21 CAAS/OneMap layers, 41 NParks prohibited areas, 166 MHA protected areas). Point-in-time only.
  OneMap Drone Query remains the authoritative check; the snapshot is not a permit or legal advice.
- `nparks_parks_nature_reserves_2026-11-27.geojson`: NParks managed parks and nature reserves
  (462 polygons). Indicative boundaries; reference layer only.
- `nparks_tracks_2026-10-30.geojson`: NParks tracks (15,425 features, 23,453 stored LineString
  rows after multi-part splitting) with source walking/cycling/wheeling/PMD flags. Not part of the
  operational cycling graph and not a field-verified cycling route.
- `nparks_nature_playgardens_2026-11-11.geojson`: 35 nature playgarden locations.
- `nparks_community_gardens_2024-11-21.geojson`: 1,772 Community in Bloom garden access locations.
  A registered garden may not be publicly accessible.
- `nparks_heritage_road_green_buffers_2026-10-29.geojson`: 5 Heritage Road Green Buffer polygons.
  Indicative extents, not a legal survey.
- `nparks_tree_conservation_areas_2026-10-29.geojson`: 2 gazetted Tree Conservation Area polygons.
- `nparks_coastal_marine_habitat_2026-10-29.geojson`: 21,916 coastal/marine habitat polygons from
  the 2010/2011 habitat map. Historical baseline only.
- `nparks_heritage_trees_2026-10-29.geojson`: 255 mapped Heritage Tree points with NParks record
  links. Locations are not public access points.

These snapshots are not a live feed. Production should use the scheduled ingestion jobs so the
active dataset version and retrieval timestamps reflect the source. Do not use the demo clip for
claims about lamp coverage.
