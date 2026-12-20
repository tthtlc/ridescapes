"""nparks reference datasets

Revision ID: b3c4d5e6f7a8
Revises: a1b2c3d4e5f6
Create Date: 2026-11-27 11:30:00.000000

Versioned official NParks reference layers: parks and nature reserves,
playgardens, community gardens, park tracks, heritage road green buffers,
coastal/marine habitat, tree conservation areas and heritage trees. Source and
validated display geometry are stored separately; none of these layers is part
of the operational routing graph.
"""

from collections.abc import Sequence

import geoalchemy2
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

revision: str = "b3c4d5e6f7a8"
down_revision: str | None = "a1b2c3d4e5f6"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

_OLD_LAYER_TYPES = (
    "'cycling_paths', 'park_connectors', 'lamp_posts', 'under_construction_paths', "
    "'planning_paths', 'osm_supplementary', 'heritage_content', 'nature_content', "
    "'viewpoints', 'uav_flying_zones', 'weather', 'other'"
)
_NEW_LAYER_TYPES = (
    "'cycling_paths', 'park_connectors', 'lamp_posts', 'under_construction_paths', "
    "'planning_paths', 'osm_supplementary', 'heritage_content', 'nature_content', "
    "'viewpoints', 'uav_flying_zones', 'nparks_reference', 'weather', 'other'"
)

_NPARKS_KINDS = (
    "parks_and_nature_reserves",
    "nature_playgardens",
    "community_gardens",
    "nparks_tracks",
    "heritage_road_green_buffers",
    "coastal_marine_habitat",
    "tree_conservation_areas",
    "heritage_trees",
)


def upgrade() -> None:
    op.drop_constraint(op.f("ck_map_layers_map_layer_type"), "map_layers", type_="check")
    op.create_check_constraint(
        op.f("ck_map_layers_map_layer_type"),
        "map_layers",
        f"layer_type IN ({_NEW_LAYER_TYPES})",
    )
    op.drop_constraint(
        op.f("ck_planned_paths_planned_path_layer_type"), "planned_paths", type_="check"
    )
    op.create_check_constraint(
        op.f("ck_planned_paths_planned_path_layer_type"),
        "planned_paths",
        f"layer_type IN ({_NEW_LAYER_TYPES})",
    )

    op.create_table(
        "nparks_reference_versions",
        sa.Column("data_source_id", sa.UUID(), nullable=False),
        sa.Column(
            "dataset_kind",
            sa.Enum(
                *_NPARKS_KINDS,
                name="nparks_dataset_kind",
                native_enum=False,
                create_constraint=True,
                length=48,
            ),
            nullable=False,
        ),
        sa.Column("version_label", sa.String(length=120), nullable=False),
        sa.Column("source_dataset_version", sa.String(length=120), nullable=True),
        sa.Column("retrieved_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column(
            "ingested_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column("checksum", sa.String(length=128), nullable=False),
        sa.Column("feature_count", sa.Integer(), nullable=False),
        sa.Column("status", sa.String(length=30), nullable=False),
        sa.Column("provenance", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("id", sa.UUID(), nullable=False),
        sa.ForeignKeyConstraint(
            ["data_source_id"],
            ["data_sources.id"],
            name=op.f("fk_nparks_reference_versions_data_source_id_data_sources"),
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_nparks_reference_versions")),
        sa.UniqueConstraint(
            "data_source_id",
            "version_label",
            name="uq_nparks_reference_versions_source_label",
        ),
    )
    op.create_index(
        op.f("ix_nparks_reference_versions_data_source_id"),
        "nparks_reference_versions",
        ["data_source_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_nparks_reference_versions_checksum"),
        "nparks_reference_versions",
        ["checksum"],
        unique=False,
    )

    op.create_table(
        "nparks_reference_features",
        sa.Column("version_id", sa.UUID(), nullable=False),
        sa.Column(
            "dataset_kind",
            sa.Enum(
                *_NPARKS_KINDS,
                name="nparks_feature_dataset_kind",
                native_enum=False,
                create_constraint=True,
                length=48,
            ),
            nullable=False,
        ),
        sa.Column("source_record_id", sa.String(length=120), nullable=False),
        sa.Column("name", sa.String(length=240), nullable=False),
        sa.Column("geometry_type", sa.String(length=30), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("park_name", sa.String(length=200), nullable=True),
        sa.Column("feature_type", sa.String(length=120), nullable=True),
        sa.Column("road_name", sa.String(length=200), nullable=True),
        sa.Column("habitat_type", sa.String(length=160), nullable=True),
        sa.Column("region", sa.String(length=160), nullable=True),
        sa.Column("hyperlink", sa.String(length=1000), nullable=True),
        sa.Column("more_info", sa.String(length=1000), nullable=True),
        sa.Column("path_width", sa.String(length=40), nullable=True),
        sa.Column("allow_walking", sa.Boolean(), nullable=True),
        sa.Column("allow_cycling", sa.Boolean(), nullable=True),
        sa.Column("allow_wheeling", sa.Boolean(), nullable=True),
        sa.Column("allow_pmd", sa.Boolean(), nullable=True),
        sa.Column("is_nature_reserve", sa.Boolean(), nullable=True),
        sa.Column("label_lat", sa.Float(), nullable=True),
        sa.Column("label_lng", sa.Float(), nullable=True),
        sa.Column(
            "source_attributes",
            postgresql.JSONB(astext_type=sa.Text()),
            nullable=False,
        ),
        sa.Column(
            "source_geometry",
            geoalchemy2.types.Geometry(
                geometry_type="GEOMETRY",
                srid=4326,
                dimension=2,
                spatial_index=False,
                from_text="ST_GeomFromEWKT",
                name="geometry",
                nullable=False,
            ),
            nullable=False,
        ),
        sa.Column(
            "geom",
            geoalchemy2.types.Geometry(
                geometry_type="GEOMETRY",
                srid=4326,
                dimension=2,
                spatial_index=False,
                from_text="ST_GeomFromEWKT",
                name="geometry",
                nullable=False,
            ),
            nullable=False,
        ),
        sa.Column("source_updated_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("retrieved_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column(
            "ingested_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column("id", sa.UUID(), nullable=False),
        sa.ForeignKeyConstraint(
            ["version_id"],
            ["nparks_reference_versions.id"],
            name=op.f("fk_nparks_reference_features_version_id_nparks_reference_versions"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_nparks_reference_features")),
        sa.UniqueConstraint(
            "version_id",
            "source_record_id",
            name="uq_nparks_reference_features_version_record",
        ),
    )
    op.create_index(
        op.f("ix_nparks_reference_features_version_id"),
        "nparks_reference_features",
        ["version_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_nparks_reference_features_dataset_kind"),
        "nparks_reference_features",
        ["dataset_kind"],
        unique=False,
    )
    op.create_index(
        "ix_nparks_reference_features_source_geom",
        "nparks_reference_features",
        ["source_geometry"],
        unique=False,
        postgresql_using="gist",
    )
    op.create_index(
        "ix_nparks_reference_features_geom",
        "nparks_reference_features",
        ["geom"],
        unique=False,
        postgresql_using="gist",
    )


def downgrade() -> None:
    op.drop_table("nparks_reference_features")
    op.drop_table("nparks_reference_versions")

    op.drop_constraint(
        op.f("ck_planned_paths_planned_path_layer_type"), "planned_paths", type_="check"
    )
    op.create_check_constraint(
        op.f("ck_planned_paths_planned_path_layer_type"),
        "planned_paths",
        f"layer_type IN ({_OLD_LAYER_TYPES})",
    )
    op.drop_constraint(op.f("ck_map_layers_map_layer_type"), "map_layers", type_="check")
    op.create_check_constraint(
        op.f("ck_map_layers_map_layer_type"),
        "map_layers",
        f"layer_type IN ({_OLD_LAYER_TYPES})",
    )
