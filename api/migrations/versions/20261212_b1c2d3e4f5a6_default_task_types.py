"""default task types

Revision ID: b1c2d3e4f5a6
Revises: ed5077ba1db7
Create Date: 2026-12-12
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "b1c2d3e4f5a6"
down_revision: str | None = "ed5077ba1db7"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

task_types = sa.table(
    "task_types",
    sa.column("key", sa.String),
    sa.column("name", sa.String),
    sa.column("short_label", sa.String),
    sa.column("color", sa.String),
    sa.column("tentative_color", sa.String),
    sa.column("is_active", sa.Boolean),
    sa.column("sort_order", sa.Integer),
)

DEFAULTS = [
    # key, name, short label, colour, tentative colour
    ("incident", "Incident", "INC", "red", None),
    ("threat-hunt", "Threat hunt", "TH", "orange", None),
    ("irp", "IRP", "IRP", "navy", "sky"),
    ("on-call", "On call", "OC", "violet", None),
    ("coordination", "Coordination", "COO", "slate", None),
    ("triage", "Triage", "TRI", "teal", None),
    ("training", "Training", "TRN", "green", None),
    ("leave", "Leave", "OFF", "grey", None),
]


def upgrade() -> None:
    op.bulk_insert(
        task_types,
        [
            {"key": key, "name": name, "short_label": short, "color": color, "tentative_color": tentative, "is_active": True, "sort_order": index}
            for index, (key, name, short, color, tentative) in enumerate(DEFAULTS)
        ],
    )


def downgrade() -> None:
    op.execute(task_types.delete().where(task_types.c.key.in_([row[0] for row in DEFAULTS])))
