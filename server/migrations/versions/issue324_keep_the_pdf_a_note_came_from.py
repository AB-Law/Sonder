"""keep the PDF a note came from"""

import sqlalchemy as sa
from alembic import op

revision: str = "issue324"
down_revision: str | tuple[str, ...] | None = ("issue309", "issue319")


def upgrade() -> None:
    op.create_table(
        "attached_file",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("owner_id", sa.Integer(), nullable=False),
        sa.Column("note_id", sa.Uuid(), nullable=False),
        sa.Column("name", sa.String(), nullable=False),
        sa.Column("sha256", sa.String(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_attached_file")),
        sa.ForeignKeyConstraint(
            ["owner_id"],
            ["account.id"],
            name=op.f("fk_attached_file_owner_id_account"),
        ),
        sa.ForeignKeyConstraint(
            ["owner_id", "note_id"],
            ["object.owner_id", "object.id"],
            name=op.f("fk_attached_file_owner_id_note_id_object"),
        ),
    )
    for column in ("note_id", "sha256"):
        op.create_index(
            op.f(f"ix_attached_file_owner_id_{column}"),
            "attached_file",
            ["owner_id", column],
        )


def downgrade() -> None:
    op.drop_table("attached_file")
