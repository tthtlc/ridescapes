"""park connector layer enum on planned paths

Revision ID: f2b3c4d5e6a7
Revises: f1a2b3c4d5e6
Create Date: 2026-11-26 08:10:00.000000

``DatasetLayerType`` is shared by ``map_layers`` and ``planned_paths``. The
park-connector revision updated the map-layer constraint; this keeps the
planned-path constraint aligned with the Python enum so Alembic metadata and
the database do not drift. Planned paths are still rejected by application
policy from using the park-connector value.
"""

from collections.abc import Sequence

from alembic import op

revision: str = "f2b3c4d5e6a7"
down_revision: str | None = "f1a2b3c4d5e6"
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
    op.drop_constraint(op.f("ck_planned_paths_planned_path_layer_type"), "planned_paths", type_="check")
    op.create_check_constraint(
        op.f("ck_planned_paths_planned_path_layer_type"),
        "planned_paths",
        f"layer_type IN ({_NEW_LAYER_TYPES})",
    )


def downgrade() -> None:
    op.execute("DELETE FROM planned_paths WHERE layer_type = 'park_connectors'")
    op.drop_constraint(op.f("ck_planned_paths_planned_path_layer_type"), "planned_paths", type_="check")
    op.create_check_constraint(
        op.f("ck_planned_paths_planned_path_layer_type"),
        "planned_paths",
        f"layer_type IN ({_OLD_LAYER_TYPES})",
    )
