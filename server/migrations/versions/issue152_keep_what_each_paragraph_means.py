"""Keep what each paragraph means, as numbers, for search by meaning."""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.types import UserDefinedType

revision: str = "issue152"
down_revision: str | tuple[str, ...] | None = ("issue149", "issue177")


class _Vector(UserDefinedType[str]):
    cache_ok = True

    def get_col_spec(self, **_: object) -> str:
        return "vector"


def upgrade() -> None:
    op.create_table(
        "passage_embedding",
        sa.Column("note_id", sa.Uuid(), nullable=False),
        sa.Column("passage_id", sa.Uuid(), nullable=False),
        sa.Column("owner_id", sa.Integer(), nullable=False),
        sa.Column("model", sa.String(), nullable=False),
        sa.Column("embedding", _Vector(), nullable=False),
        sa.PrimaryKeyConstraint("note_id", "passage_id", name="pk_passage_embedding"),
        sa.ForeignKeyConstraint(
            ["owner_id", "note_id"],
            ["object.owner_id", "object.id"],
            name="fk_passage_embedding_owner_id_note_id",
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["note_id", "passage_id"],
            ["passage.object_id", "passage.id"],
            name="fk_passage_embedding_note_id_passage_id",
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["owner_id"], ["account.id"], name="fk_passage_embedding_owner_id"
        ),
    )
    op.create_index(
        "ix_passage_embedding_owner_id_model",
        "passage_embedding",
        ["owner_id", "model"],
    )


def downgrade() -> None:
    op.drop_table("passage_embedding")
