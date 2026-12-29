"""The model server each account chose, with its locked key."""

from sqlalchemy import CheckConstraint, ForeignKey, Integer, LargeBinary
from sqlalchemy.orm import Mapped, mapped_column

from sonder.accounts.service import AccountId
from sonder.database.service import Base


class AiServerRow(Base):
    __tablename__ = "ai_server"
    __table_args__ = (
        CheckConstraint(
            "message_type IN ('openai', 'anthropic')", name="known_message_type"
        ),
    )

    owner_id: Mapped[AccountId] = mapped_column(
        Integer, ForeignKey("account.id"), primary_key=True
    )
    address: Mapped[str]
    message_type: Mapped[str]
    model: Mapped[str]
    thinking: Mapped[str]
    confirmed: Mapped[bool]
    locked_key: Mapped[bytes | None] = mapped_column(LargeBinary)
    key_last_four: Mapped[str]
