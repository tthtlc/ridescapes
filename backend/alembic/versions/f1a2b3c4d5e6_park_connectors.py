"""park connectors

Revision ID: f1a2b3c4d5e6
Revises: e6f7a8b9c0d1
Create Date: 2026-11-26 08:00:00.000000
"""

from collections.abc import Sequence

import geoalchemy2
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

revision: str = "f1a2b3c4d5e6"
down_revision: str | None = "e6f7a8b9c0d1"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

_OLD_LAYER_TYPES = (
    "'cycling_paths', 'lamp_posts', 'under_construction_paths', 'planning_paths', "
    "'osm_supplementary', 'heritage_content', 'nature_content', 'viewpoints', "
    "'weather', 'other'"
)
_NEW_LAYER_TYPES = (
    "'cycling_paths', 'park_connectors', 'lamp_posts', 'under_construction_paths', "
    "'planning_paths', 'osm_supplementary', 'heritage_content', 'nature_content', "
    "'viewpoints', 'weather', 'other'"
)


def upgrade() -> None:
    op.drop_constraint(op.f("ck_map_layers_map_layer_type"), "map_layers", type_="check")
    op.create_check_constraint(
        op.f("ck_map_layers_map_layer_type"),
        "map_layers",
        f"layer_type IN ({_NEW_LAYER_TYPES})",
    )
    op.create_table(
        "park_connector_versions",
        sa.Column("data_source_id", sa.UUID(), nullable=False),
        sa.Column("version_label", sa.String(length=120), nullable=False),
        sa.Column("source_dataset_version", sa.String(length=120), nullable=True),
        sa.Column("retrieved_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("ingested_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("checksum", sa.String(length=128), nullable=False),
        sa.Column("feature_count", sa.Integer(), nullable=False),
        sa.Column("status", sa.String(length=30), nullable=False),
        sa.Column("provenance", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("id", sa.UUID(), nullable=False),
        sa.ForeignKeyConstraint(
            ["data_source_id"],
            ["data_sources.id"],
            name=op.f("fk_park_connector_versions_data_source_id_data_sources"),
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_park_connector_versions")),
        sa.UniqueConstraint(
            "data_source_id", "version_label", name="uq_park_connector_versions_source_label"
        ),
    )
    op.create_index(
        op.f("ix_park_connector_versions_checksum"),
        "park_connector_versions",
        ["checksum"],
        unique=False,
    )
    op.create_index(
        op.f("ix_park_connector_versions_data_source_id"),
        "park_connector_versions",
        ["data_source_id"],
        unique=False,
    )
    op.create_table(
        "park_connector_segments",
        sa.Column("version_id", sa.UUID(), nullable=False),
        sa.Column("source_objectid", sa.String(length=80), nullable=True),
        sa.Column("park_name", sa.String(length=200), nullable=True),
        sa.Column("pcn_loop", sa.String(length=160), nullable=True),
        sa.Column("more_info", sa.String(length=1000), nullable=True),
        sa.Column("source_attributes", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column(
            "source_geometry",
            geoalchemy2.types.Geometry(
                geometry_type="LINESTRING",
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
            "derived_geometry",
            geoalchemy2.types.Geometry(
                geometry_type="LINESTRING",
                srid=4326,
                dimension=2,
                spatial_index=False,
                from_text="ST_GeomFromEWKT",
                name="geometry",
                nullable=False,
            ),
            nullable=False,
        ),
        sa.Column("length_m", sa.Float(), nullable=True),
        sa.Column("source_updated_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("ingested_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("is_operational", sa.Boolean(), nullable=False),
        sa.Column("id", sa.UUID(), nullable=False),
        sa.ForeignKeyConstraint(
            ["version_id"],
            ["park_connector_versions.id"],
            name=op.f("fk_park_connector_segments_version_id_park_connector_versions"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_park_connector_segments")),
        sa.UniqueConstraint(
            "version_id", "source_objectid", name="uq_park_connector_segments_version_objectid"
        ),
    )
    op.create_index(
        "ix_park_connector_segments_derived_geom",
        "park_connector_segments",
        ["derived_geometry"],
        unique=False,
        postgresql_using="gist",
    )
    op.create_index(
        "ix_park_connector_segments_source_geom",
        "park_connector_segments",
        ["source_geometry"],
        unique=False,
        postgresql_using="gist",
    )
    op.create_index(
        op.f("ix_park_connector_segments_source_objectid"),
        "park_connector_segments",
        ["source_objectid"],
        unique=False,
    )
    op.create_index(
        op.f("ix_park_connector_segments_version_id"),
        "park_connector_segments",
        ["version_id"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index(op.f("ix_park_connector_segments_version_id"), table_name="park_connector_segments")
    op.drop_index(
        op.f("ix_park_connector_segments_source_objectid"), table_name="park_connector_segments"
    )
    op.drop_index("ix_park_connector_segments_source_geom", table_name="park_connector_segments")
    op.drop_index("ix_park_connector_segments_derived_geom", table_name="park_connector_segments")
    op.drop_table("park_connector_segments")
    op.drop_index(
        op.f("ix_park_connector_versions_data_source_id"), table_name="park_connector_versions"
    )
    op.drop_index(op.f("ix_park_connector_versions_checksum"), table_name="park_connector_versions")
    op.drop_table("park_connector_versions")
    op.execute("DELETE FROM map_layers WHERE layer_type = 'park_connectors'")
    op.drop_constraint(op.f("ck_map_layers_map_layer_type"), "map_layers", type_="check")
    op.create_check_constraint(
        op.f("ck_map_layers_map_layer_type"),
        "map_layers",
        f"layer_type IN ({_OLD_LAYER_TYPES})",
    )
