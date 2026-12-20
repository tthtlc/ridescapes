"""Catalogue metadata for the official NParks reference datasets.

The same definitions are used by the ingestion adapter, the map layer
catalogue, the dedicated NParks API and the seeders so that names, map layer
slugs and limitation text cannot drift between surfaces.
"""

from __future__ import annotations

from dataclasses import dataclass

from app.models.enums import NparksDatasetKind

SINGAPORE_REFERENCE_BOUNDS = (1.10, 1.55, 103.55, 104.45)  # south, north, west, east

LICENSE = "Singapore Open Data Licence (data.gov.sg)"
PUBLISHER = "National Parks Board"


@dataclass(frozen=True)
class NparksDatasetDefinition:
    kind: NparksDatasetKind
    source_slug: str
    map_layer: str
    dataset_id: str
    name: str
    map_layer_name: str
    description: str
    geometry_kind: str  # point | line | polygon
    limitations: str
    display_order: int
    colour: str
    update_frequency: str = "Periodic; see dataset page"

    @property
    def source_url(self) -> str:
        return f"https://data.gov.sg/datasets/{self.dataset_id}/view"

    @property
    def attribution(self) -> str:
        return (
            f"Contains information from the {self.name} dataset, National Parks Board, "
            "via data.gov.sg."
        )


NPARKS_DATASETS: tuple[NparksDatasetDefinition, ...] = (
    NparksDatasetDefinition(
        kind=NparksDatasetKind.parks_and_nature_reserves,
        source_slug="nparks_parks_nature_reserves",
        map_layer="nparks_parks",
        dataset_id="d_77d7ec97be83d44f61b85454f844382f",
        name="NParks Parks and Nature Reserves",
        map_layer_name="NParks parks & nature reserves",
        description=(
            "Indicative managed areas of parks and the four nature reserves under NParks' "
            "purview."
        ),
        geometry_kind="polygon",
        limitations=(
            "Indicative managed-area boundaries, not a legal survey. A mapped park boundary is "
            "not an opening-hours, access or cycling-permission statement."
        ),
        display_order=130,
        colour="#3F6B4F",
    ),
    NparksDatasetDefinition(
        kind=NparksDatasetKind.nparks_tracks,
        source_slug="nparks_tracks",
        map_layer="nparks_tracks",
        dataset_id="d_306cc1018cb733346681883ee6d73054",
        name="NParks Tracks",
        map_layer_name="NParks tracks (source access flags)",
        description=(
            "Indicative tracks within NParks-managed areas, with the source's walking, cycling, "
            "wheeling and PMD attributes and park-connector links."
        ),
        geometry_kind="line",
        limitations=(
            "Indicative alignments; source attributes can be incomplete or stale. Signage, "
            "closures and ground conditions govern. Not part of the operational cycling graph "
            "and not a field-verified cycling route."
        ),
        display_order=131,
        colour="#5F7F4E",
    ),
    NparksDatasetDefinition(
        kind=NparksDatasetKind.nature_playgardens,
        source_slug="nparks_nature_playgardens",
        map_layer="nparks_playgardens",
        dataset_id="d_0bb9834ae2256f7840bd6cb5129d1113",
        name="Nature Playgardens",
        map_layer_name="Nature playgardens",
        description="Indicative locations of NParks nature playgardens.",
        geometry_kind="point",
        limitations=(
            "Locations only; play features, opening arrangements and suitability can change. "
            "Check current NParks information before travelling."
        ),
        display_order=132,
        colour="#A3703C",
        update_frequency="Periodic; see dataset page",
    ),
    NparksDatasetDefinition(
        kind=NparksDatasetKind.community_gardens,
        source_slug="nparks_community_gardens",
        map_layer="nparks_community_gardens",
        dataset_id="d_f91a8b057cfb2bebf2e531ad8061e1c1",
        name="Community in Bloom (CIB) gardens",
        map_layer_name="Community gardens",
        description=(
            "Indicative access locations of community gardens registered in the Community in "
            "Bloom programme."
        ),
        geometry_kind="point",
        limitations=(
            "A registered community garden may not be publicly accessible. Check with the garden "
            "operator; the point is an indicative access location, not a public entrance."
        ),
        display_order=133,
        colour="#7A7A3A",
    ),
    NparksDatasetDefinition(
        kind=NparksDatasetKind.heritage_road_green_buffers,
        source_slug="nparks_heritage_road_green_buffers",
        map_layer="nparks_heritage_roads",
        dataset_id="d_9233bdb05de067c3b3db21b836467a6a",
        name="Heritage Road Green Buffers",
        map_layer_name="Heritage road green buffers",
        description=(
            "Indicative extents of Heritage Road Green Buffers, where written approval is "
            "required before cutting, removing or altering vegetation."
        ),
        geometry_kind="polygon",
        limitations=(
            "Indicative buffer extents, not a legal survey. Works within a buffer require "
            "approval from the Commissioner of Parks & Recreation."
        ),
        display_order=134,
        colour="#6E7F4F",
    ),
    NparksDatasetDefinition(
        kind=NparksDatasetKind.tree_conservation_areas,
        source_slug="nparks_tree_conservation_areas",
        map_layer="nparks_tree_conservation",
        dataset_id="d_52b9eabe398353bd6acd9aee15b13f72",
        name="Tree Conservation Area",
        map_layer_name="Tree conservation areas",
        description=(
            "Indicative extent of the two gazetted Tree Conservation Areas in the South Central "
            "and Eastern parts of Singapore."
        ),
        geometry_kind="polygon",
        limitations=(
            "Indicative boundaries. Felling or removal of mature trees requires permission; "
            "check the current Parks and Trees Act and NParks guidance."
        ),
        display_order=135,
        colour="#4F6E5A",
    ),
    NparksDatasetDefinition(
        kind=NparksDatasetKind.coastal_marine_habitat,
        source_slug="nparks_coastal_marine_habitat",
        map_layer="nparks_coastal_habitat",
        dataset_id="d_37d905893542417ee27c2f9153c08330",
        name="Coastal and Marine Habitat Map of Singapore 2010/2011",
        map_layer_name="Coastal & marine habitat (2010/2011)",
        description=(
            "Polygon habitat map of mangroves, seagrass meadows, coral reefs and other coastal "
            "and marine habitats, derived from high-resolution satellite imagery."
        ),
        geometry_kind="polygon",
        limitations=(
            "A historical 2010/2011 baseline, not current habitat extent, condition or public "
            "access. Habitat polygons do not imply that an area may be entered."
        ),
        display_order=136,
        colour="#3E7080",
    ),
    NparksDatasetDefinition(
        kind=NparksDatasetKind.heritage_trees,
        source_slug="nparks_heritage_trees",
        map_layer="nparks_heritage_trees",
        dataset_id="d_644ff187b6d14d6316f47284a4a6c81f",
        name="Heritage Trees",
        map_layer_name="Heritage trees",
        description=(
            "Mapped Heritage Trees with species, description and the NParks Heritage Trees "
            "record link."
        ),
        geometry_kind="point",
        limitations=(
            "Mapped tree locations are not public access points. Do not disturb the tree or its "
            "root zone; check NParks information before visiting."
        ),
        display_order=137,
        colour="#7C5A33",
    ),
)

NPARKS_DATASETS_BY_KIND: dict[NparksDatasetKind, NparksDatasetDefinition] = {
    definition.kind: definition for definition in NPARKS_DATASETS
}
NPARKS_DATASETS_BY_MAP_LAYER: dict[str, NparksDatasetDefinition] = {
    definition.map_layer: definition for definition in NPARKS_DATASETS
}
NPARKS_MAP_LAYERS: tuple[str, ...] = tuple(
    definition.map_layer for definition in NPARKS_DATASETS
)


def definition_for_map_layer(slug: str) -> NparksDatasetDefinition | None:
    return NPARKS_DATASETS_BY_MAP_LAYER.get(slug)
