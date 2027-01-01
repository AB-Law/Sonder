"""Which models each account chose, its spending limit and its locked keys."""

from datetime import datetime

from sqlalchemy import (
    BigInteger,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Integer,
    LargeBinary,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column

from sonder.accounts.service import AccountId
from sonder.database.service import Base

DEFAULT_CAP_MICRODOLLARS = 5_000_000
_KNOWN_COMPANY = "company IN ('anthropic', 'openai')"


class AiSettingRow(Base):
    __tablename__ = "ai_setting"
    __table_args__ = (
        CheckConstraint(_KNOWN_COMPANY, name="known_company"),
        CheckConstraint(
            "runs_on IN ('computer', 'cloud', 'own_server')", name="known_place"
        ),
    )

    owner_id: Mapped[AccountId] = mapped_column(
        Integer, ForeignKey("account.id"), primary_key=True
    )
    company: Mapped[str]
    # Empty means the company's default model.
    model: Mapped[str] = mapped_column(default="")
    # Until someone chooses otherwise, nothing is sent anywhere.
    runs_on: Mapped[str] = mapped_column(default="computer", server_default="computer")
    # Empty means the one the computer's settings name.
    local_model: Mapped[str] = mapped_column(default="", server_default="")
    # Empty means bge-m3, on your own computer or the hosted server.
    search_model: Mapped[str] = mapped_column(default="", server_default="")
    # One limit across both companies, in millionths of a US dollar.
    monthly_cap_microdollars: Mapped[int] = mapped_column(
        BigInteger, default=DEFAULT_CAP_MICRODOLLARS
    )


class AiKeyRow(Base):
    __tablename__ = "ai_key"
    __table_args__ = (CheckConstraint(_KNOWN_COMPANY, name="known_company"),)

    owner_id: Mapped[AccountId] = mapped_column(
        Integer, ForeignKey("account.id"), primary_key=True
    )
    company: Mapped[str] = mapped_column(primary_key=True)
    locked_key: Mapped[bytes] = mapped_column(LargeBinary)
    last_four: Mapped[str]
    saved_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
