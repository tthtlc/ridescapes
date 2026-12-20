"""unmanned aircraft flying zones and access routes

Revision ID: a1b2c3d4e5f6
Revises: f2b3c4d5e6a7
Create Date: 2026-11-27 09:30:00.000000

The zone snapshot is versioned per publisher. Source and validated geometry
are stored separately: a repaired display geometry never replaces the source
geometry. Access routes are ordinary published routes linked to a zone.
"""

from collections.abc import Sequence

import geoalchemy2
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

revision: str = "a1b2c3d4e5f6"
down_revision: str | None = "f2b3c4d5e6a7"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

_OLD_LAYER_TYPES = (
    "'cycling_paths', 'park_connectors', 'lamp_posts', 'under_construction_paths', "
    "'planning_paths', 'osm_supplementary', 'heritage_content', 'nature_content', "
    "'viewpoints', 'weather', 'other'"
)
_NEW_LAYER_TYPES = (
    "'cycling_paths', 'park_connectors', 'lamp_posts', 'under_construction_paths', "
    "'planning_paths', 'osm_supplementary', 'heritage_content', 'nature_content', "
    "'viewpoints', 'uav_flying_zones', 'weather', 'other'"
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
        "uav_zone_versions",
        sa.Column("data_source_id", sa.UUID(), nullable=False),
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
        sa.Column(
            "provenance",
            postgresql.JSONB(astext_type=sa.Text()),
            nullable=False,
        ),
        sa.Column("id", sa.UUID(), nullable=False),
        sa.ForeignKeyConstraint(
            ["data_source_id"],
            ["data_sources.id"],
            name=op.f("fk_uav_zone_versions_data_source_id_data_sources"),
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_uav_zone_versions")),
        sa.UniqueConstraint(
            "data_source_id", "version_label", name="uq_uav_zone_versions_source_label"
        ),
    )
    op.create_index(
        op.f("ix_uav_zone_versions_data_source_id"),
        "uav_zone_versions",
        ["data_source_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_uav_zone_versions_checksum"),
        "uav_zone_versions",
        ["checksum"],
        unique=False,
    )

    op.create_table(
        "uav_flying_zones",
        sa.Column("version_id", sa.UUID(), nullable=False),
        sa.Column("source_record_id", sa.String(length=160), nullable=False),
        sa.Column("name", sa.String(length=240), nullable=False),
        sa.Column(
            "zone_kind",
            sa.Enum(
                "open_uafa",
                "community_uafa",
                "aerodrome_proximity",
                "prohibited_area",
                "restricted_area",
                "danger_area",
                "protected_area",
                "nparks_prohibited",
                "temporary_restricted_area",
                name="uav_zone_kind",
                native_enum=False,
                create_constraint=True,
                length=48,
            ),
            nullable=False,
        ),
        sa.Column(
            "restriction_status",
            sa.Enum(
                "recommended",
                "conditional",
                "permit_required",
                "prohibited",
                name="uav_restriction_status",
                native_enum=False,
                create_constraint=True,
                length=48,
            ),
            nullable=False,
        ),
        sa.Column("authority", sa.String(length=200), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("restriction_text", sa.Text(), nullable=True),
        sa.Column("altitude_limit_ft", sa.Integer(), nullable=True),
        sa.Column("source_url", sa.String(length=1000), nullable=True),
        sa.Column("source_layer", sa.String(length=100), nullable=True),
        sa.Column("effective_from", sa.DateTime(timezone=True), nullable=True),
        sa.Column("effective_to", sa.DateTime(timezone=True), nullable=True),
        sa.Column("source_updated_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("label_lat", sa.Float(), nullable=True),
        sa.Column("label_lng", sa.Float(), nullable=True),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column("is_official", sa.Boolean(), nullable=False),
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
            ["uav_zone_versions.id"],
            name=op.f("fk_uav_flying_zones_version_id_uav_zone_versions"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_uav_flying_zones")),
        sa.UniqueConstraint(
            "version_id", "source_record_id", name="uq_uav_flying_zones_version_record"
        ),
    )
    op.create_index(
        op.f("ix_uav_flying_zones_version_id"),
        "uav_flying_zones",
        ["version_id"],
        unique=False,
    )
    op.create_index(
        "ix_uav_flying_zones_source_geom",
        "uav_flying_zones",
        ["source_geometry"],
        unique=False,
        postgresql_using="gist",
    )
    op.create_index(
        "ix_uav_flying_zones_geom",
        "uav_flying_zones",
        ["geom"],
        unique=False,
        postgresql_using="gist",
    )

    op.create_table(
        "uav_zone_access_routes",
        sa.Column("zone_id", sa.UUID(), nullable=False),
        sa.Column("route_id", sa.UUID(), nullable=True),
        sa.Column("landmark_name", sa.String(length=200), nullable=False),
        sa.Column("landmark_kind", sa.String(length=60), nullable=False),
        sa.Column("landmark_lat", sa.Float(), nullable=False),
        sa.Column("landmark_lng", sa.Float(), nullable=False),
        sa.Column("landmark_source_url", sa.String(length=1000), nullable=True),
        sa.Column("access_mode", sa.String(length=40), nullable=False),
        sa.Column("distance_m", sa.Float(), nullable=True),
        sa.Column("duration_min_low", sa.Integer(), nullable=True),
        sa.Column("duration_min_high", sa.Integer(), nullable=True),
        sa.Column("generator", sa.String(length=80), nullable=False),
        sa.Column("generated_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column(
            "evidence_status",
            sa.Enum(
                "verified",
                "unverified",
                "stale",
                "unavailable",
                "disputed",
                "not_reviewed",
                name="uav_access_route_evidence_status",
                native_enum=False,
                create_constraint=True,
                length=48,
            ),
            nullable=False,
        ),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column("id", sa.UUID(), nullable=False),
        sa.ForeignKeyConstraint(
            ["zone_id"],
            ["uav_flying_zones.id"],
            name=op.f("fk_uav_zone_access_routes_zone_id_uav_flying_zones"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["route_id"],
            ["routes.id"],
            name=op.f("fk_uav_zone_access_routes_route_id_routes"),
            ondelete="SET NULL",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_uav_zone_access_routes")),
        sa.UniqueConstraint(
            "zone_id", "route_id", name="uq_uav_zone_access_routes_zone_route"
        ),
    )
    op.create_index(
        op.f("ix_uav_zone_access_routes_zone_id"),
        "uav_zone_access_routes",
        ["zone_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_uav_zone_access_routes_route_id"),
        "uav_zone_access_routes",
        ["route_id"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_table("uav_zone_access_routes")
    op.drop_table("uav_flying_zones")
    op.drop_table("uav_zone_versions")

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
