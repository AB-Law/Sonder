"""Add the events of a space's timeline."""

import sqlalchemy as sa
from alembic import op

revision: str = "issue178"
down_revision: str | None = "issue148"

_CHECKS = {
    "date_or_placement": "(date IS NULL) <> (anchor_id IS NULL)",
    "whole_placement": "(side IS NULL) = (anchor_id IS NULL)",
    "placed_words": "words IS NULL OR anchor_id IS NOT NULL",
    "known_side": "side IN ('before', 'after')",
    "not_by_itself": "anchor_id <> id",
}


def _columns() -> list[sa.Column[object]]:
    return [
        sa.Column("space_id", sa.Uuid(), nullable=False),
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("owner_id", sa.Integer(), nullable=False),
        sa.Column("name", sa.String(), nullable=False),
        sa.Column("date", sa.String()),
        sa.Column("side", sa.String()),
        sa.Column("anchor_id", sa.Uuid()),
        sa.Column("words", sa.String()),
        sa.Column("note_id", sa.Uuid()),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    ]


def _foreign_keys() -> list[sa.ForeignKeyConstraint]:
    return [
        sa.ForeignKeyConstraint(
            ["owner_id", "space_id"],
            ["space.owner_id", "space.id"],
            name="fk_timeline_event_owner_id_space_id",
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["space_id", "anchor_id"],
            ["timeline_event.space_id", "timeline_event.id"],
            name="fk_timeline_event_space_id_anchor_id",
            deferrable=True,
            initially="DEFERRED",
        ),
        sa.ForeignKeyConstraint(
            ["space_id", "note_id"],
            ["space_member.space_id", "space_member.object_id"],
            name="fk_timeline_event_space_id_note_id",
            ondelete="SET NULL (note_id)",
        ),
    ]


def upgrade() -> None:
    op.create_table(
        "timeline_event",
        *_columns(),
        sa.PrimaryKeyConstraint("space_id", "id", name="pk_timeline_event"),
        *_foreign_keys(),
        *(
            sa.CheckConstraint(rule, name=f"ck_timeline_event_{name}")
            for name, rule in _CHECKS.items()
        ),
    )
    for column in ("anchor_id", "note_id"):
        op.create_index(
            f"ix_timeline_event_space_id_{column}",
            "timeline_event",
            ["space_id", column],
        )


def downgrade() -> None:
    raise NotImplementedError("Dropping this table would delete your timelines.")
