"""bicycle parking provenance

Revision ID: c9a1f2e3d4b5
Revises: b7c41d9e2f60
Create Date: 2026-11-24 18:25:00.000000
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "c9a1f2e3d4b5"
down_revision: Union[str, None] = "b7c41d9e2f60"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column("bicycle_parking", sa.Column("data_source_id", sa.UUID(), nullable=True))
    op.add_column("bicycle_parking", sa.Column("source_record_id", sa.String(length=120), nullable=True))
    op.add_column(
        "bicycle_parking",
        sa.Column(
            "source_attributes",
            postgresql.JSONB(astext_type=sa.Text()),
            server_default=sa.text("'{}'::jsonb"),
            nullable=False,
        ),
    )
    op.add_column(
        "bicycle_parking", sa.Column("source_updated_at", sa.DateTime(timezone=True), nullable=True)
    )
    op.add_column("bicycle_parking", sa.Column("version_label", sa.String(length=120), nullable=True))
    op.add_column("bicycle_parking", sa.Column("ingested_at", sa.DateTime(timezone=True), nullable=True))
    op.create_foreign_key(
        op.f("fk_bicycle_parking_data_source_id_data_sources"),
        "bicycle_parking",
        "data_sources",
        ["data_source_id"],
        ["id"],
        ondelete="SET NULL",
    )
    op.create_index(
        op.f("ix_bicycle_parking_data_source_id"),
        "bicycle_parking",
        ["data_source_id"],
        unique=False,
    )
    op.create_unique_constraint(
        op.f("uq_bicycle_parking_source_record"),
        "bicycle_parking",
        ["data_source_id", "source_record_id"],
    )


def downgrade() -> None:
    op.drop_constraint(
        op.f("uq_bicycle_parking_source_record"), "bicycle_parking", type_="unique"
    )
    op.drop_index(op.f("ix_bicycle_parking_data_source_id"), table_name="bicycle_parking")
    op.drop_constraint(
        op.f("fk_bicycle_parking_data_source_id_data_sources"),
        "bicycle_parking",
        type_="foreignkey",
    )
    op.drop_column("bicycle_parking", "ingested_at")
    op.drop_column("bicycle_parking", "version_label")
    op.drop_column("bicycle_parking", "source_updated_at")
    op.drop_column("bicycle_parking", "source_attributes")
    op.drop_column("bicycle_parking", "source_record_id")
    op.drop_column("bicycle_parking", "data_source_id")
