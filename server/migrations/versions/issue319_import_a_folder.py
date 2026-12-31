"""keep the last folder import and which files came in"""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "issue319"
down_revision: str | tuple[str, ...] | None = ("issue180", "issue308")


def upgrade() -> None:
    op.create_table(
        "import_run",
        sa.Column("owner_id", sa.Integer(), nullable=False),
        sa.Column("run_id", sa.Uuid(), nullable=False),
        sa.Column("state", sa.String(), nullable=False),
        sa.Column("report", postgresql.JSONB(), nullable=False),
        sa.PrimaryKeyConstraint("owner_id", name=op.f("pk_import_run")),
        sa.ForeignKeyConstraint(
            ["owner_id"],
            ["account.id"],
            name=op.f("fk_import_run_owner_id_account"),
            ondelete="CASCADE",
        ),
    )
    op.create_table(
        "imported_file",
        sa.Column("owner_id", sa.Integer(), nullable=False),
        sa.Column("path_hash", sa.String(), nullable=False),
        sa.Column("name_hash", sa.String(), nullable=False),
        sa.Column("sha256", sa.String(), nullable=False),
        sa.Column("note_id", sa.Uuid(), nullable=False),
        sa.Column("run_id", sa.Uuid(), nullable=False),
        sa.Column("added", sa.Boolean(), nullable=False),
        sa.Column("journal", sa.Boolean(), nullable=False),
        sa.Column("imported_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("owner_id", "path_hash", name=op.f("pk_imported_file")),
        sa.ForeignKeyConstraint(
            ["owner_id"],
            ["account.id"],
            name=op.f("fk_imported_file_owner_id_account"),
            ondelete="CASCADE",
        ),
    )
    op.create_index(
        op.f("ix_imported_file_owner_id_name_hash"),
        "imported_file",
        ["owner_id", "name_hash"],
    )


def downgrade() -> None:
    op.drop_table("imported_file")
    op.drop_table("import_run")
