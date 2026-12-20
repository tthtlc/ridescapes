"""saved places

Revision ID: b7c41d9e2f60
Revises: 3a40efe62564
Create Date: 2026-11-24 10:20:00.000000
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "b7c41d9e2f60"
down_revision: Union[str, None] = "3a40efe62564"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "saved_places",
        sa.Column("user_id", sa.UUID(), nullable=False),
        sa.Column("name", sa.String(length=80), nullable=False),
        sa.Column("note", sa.String(length=500), nullable=True),
        sa.Column("lat", sa.Float(), nullable=False),
        sa.Column("lng", sa.Float(), nullable=False),
        sa.Column("source_layer", sa.String(length=60), nullable=True),
        sa.Column("source_feature_id", sa.String(length=120), nullable=True),
        sa.Column("source_url", sa.String(length=500), nullable=True),
        sa.Column(
            "evidence_category",
            sa.Enum(
                "official_mapped",
                "verified_connector",
                "user_observation",
                "product_estimate",
                "manual_curation",
                "planning_information",
                name="saved_place_evidence_category",
                native_enum=False,
                create_constraint=True,
                length=48,
            ),
            nullable=True,
        ),
        sa.Column(
            "evidence_status",
            sa.Enum(
                "verified",
                "unverified",
                "stale",
                "unavailable",
                "disputed",
                "not_reviewed",
                name="saved_place_evidence_status",
                native_enum=False,
                create_constraint=True,
                length=48,
            ),
            nullable=True,
        ),
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False
        ),
        sa.Column(
            "updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False
        ),
        sa.CheckConstraint("lat >= -90 AND lat <= 90", name=op.f("ck_saved_places_lat_range")),
        sa.CheckConstraint("lng >= -180 AND lng <= 180", name=op.f("ck_saved_places_lng_range")),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["users.id"],
            name=op.f("fk_saved_places_user_id_users"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_saved_places")),
    )
    op.create_index(
        "ix_saved_places_user_created", "saved_places", ["user_id", "created_at"], unique=False
    )


def downgrade() -> None:
    op.drop_index("ix_saved_places_user_created", table_name="saved_places")
    op.drop_table("saved_places")
