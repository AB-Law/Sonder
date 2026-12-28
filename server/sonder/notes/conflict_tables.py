"""The table that says which side texts have been chosen about."""

from datetime import datetime
from uuid import UUID

from sqlalchemy import DateTime, ForeignKey, ForeignKeyConstraint, func
from sqlalchemy.orm import Mapped, mapped_column

from sonder.database.service import Base
from sonder.notes.tables import ObjectVersionRow


class ConflictChoiceRow(Base):
    """A version nothing was written from, that the writer has chosen about.

    Its owner is the note's. The version itself stays in the history.
    """

    __tablename__ = "conflict_choice"
    __table_args__ = (
        ForeignKeyConstraint(
            ["object_id", "version_id"],
            [ObjectVersionRow.object_id, ObjectVersionRow.id],
        ),
    )

    object_id: Mapped[UUID] = mapped_column(ForeignKey("object.id"), primary_key=True)
    version_id: Mapped[UUID] = mapped_column(primary_key=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
