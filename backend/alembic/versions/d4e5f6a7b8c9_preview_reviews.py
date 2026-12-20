"""preview reviews

Revision ID: d4e5f6a7b8c9
Revises: c9a1f2e3d4b5
Create Date: 2026-11-25 09:00:00.000000
"""

from collections.abc import Sequence

import geoalchemy2
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

revision: str = "d4e5f6a7b8c9"
down_revision: str | None = "c9a1f2e3d4b5"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "preview_reviews",
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("user_id", sa.UUID(), nullable=False),
        sa.Column("route_start_lat", sa.Float(), nullable=False),
        sa.Column("route_start_lng", sa.Float(), nullable=False),
        sa.Column("route_end_lat", sa.Float(), nullable=False),
        sa.Column("route_end_lng", sa.Float(), nullable=False),
        sa.Column("section_name", sa.String(length=240), nullable=False),
        sa.Column("section_kind", sa.String(length=60), nullable=False),
        sa.Column("source_category", sa.String(length=60), nullable=False),
        sa.Column(
            "source_segment_ids",
            postgresql.JSONB(astext_type=sa.Text()),
            server_default=sa.text("'[]'::jsonb"),
            nullable=False,
        ),
        sa.Column("geometry_hash", sa.String(length=64), nullable=True),
        sa.Column(
            "geometry",
            geoalchemy2.types.Geometry(geometry_type="LINESTRING", srid=4326, spatial_index=False),
            nullable=True,
        ),
        sa.Column("verdict", sa.String(length=20), nullable=False),
        sa.Column("issue_category", sa.String(length=80), nullable=True),
        sa.Column("note", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["users.id"],
            name=op.f("fk_preview_reviews_user_id_users"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_preview_reviews")),
    )
    op.create_index(op.f("ix_preview_reviews_user_id"), "preview_reviews", ["user_id"], unique=False)
    op.create_index(
        "ix_preview_reviews_geometry",
        "preview_reviews",
        ["geometry"],
        unique=False,
        postgresql_using="gist",
    )


def downgrade() -> None:
    op.drop_index("ix_preview_reviews_geometry", table_name="preview_reviews", postgresql_using="gist")
    op.drop_index(op.f("ix_preview_reviews_user_id"), table_name="preview_reviews")
    op.drop_table("preview_reviews")
