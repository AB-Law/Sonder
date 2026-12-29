"""The `passage_embedding` table: what each paragraph means, as numbers."""

from uuid import UUID

from sqlalchemy import ForeignKey, ForeignKeyConstraint, Index, Integer
from sqlalchemy.orm import Mapped, mapped_column

from sonder.accounts.service import AccountId
from sonder.database.service import Base
from sonder.search.vector import Numbers, Vector


class PassageEmbeddingRow(Base):
    """One paragraph's numbers. It goes when its paragraph or note is deleted."""

    __tablename__ = "passage_embedding"
    __table_args__ = (
        # The database refuses a row for another account's note.
        ForeignKeyConstraint(
            ["owner_id", "note_id"],
            ["object.owner_id", "object.id"],
            ondelete="CASCADE",
        ),
        ForeignKeyConstraint(
            ["note_id", "passage_id"],
            ["passage.object_id", "passage.id"],
            ondelete="CASCADE",
        ),
        Index(None, "owner_id", "model"),
    )

    note_id: Mapped[UUID] = mapped_column(primary_key=True)
    passage_id: Mapped[UUID] = mapped_column(primary_key=True)
    owner_id: Mapped[AccountId] = mapped_column(Integer, ForeignKey("account.id"))
    # Numbers from two models cannot be compared.
    model: Mapped[str]
    embedding: Mapped[Numbers] = mapped_column(Vector())
