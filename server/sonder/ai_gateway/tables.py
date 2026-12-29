"""The record of calls to AI models. It never holds text."""

from datetime import datetime
from uuid import UUID, uuid4

from sqlalchemy import (
    BigInteger,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column

from sonder.accounts.service import AccountId
from sonder.database.service import Base


class AiCallRow(Base):
    """One call. It points at no note, so deleting a note leaves the spend."""

    __tablename__ = "ai_call"
    __table_args__ = (
        CheckConstraint("place IN ('local', 'cloud')", name="known_place"),
        CheckConstraint(
            "result IN ('pending', 'answered', 'invalid_answer', 'failed')",
            name="known_result",
        ),
        Index(None, "owner_id", "created_at"),
    )

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    owner_id: Mapped[AccountId] = mapped_column(Integer, ForeignKey("account.id"))
    task: Mapped[str]
    model: Mapped[str]
    place: Mapped[str]
    result: Mapped[str]
    input_tokens: Mapped[int]
    output_tokens: Mapped[int]
    cost_microdollars: Mapped[int] = mapped_column(BigInteger)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
