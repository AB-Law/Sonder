"""The tables for your account and the places where you are signed in."""

from datetime import datetime

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, func
from sqlalchemy.orm import Mapped, mapped_column

from sonder.database.service import Base

# The only ID an account may have, so the database refuses a second one.
ACCOUNT_ID = 1


class AccountRow(Base):
    """The person who uses this copy. There is at most one row."""

    __tablename__ = "account"
    __table_args__ = (
        CheckConstraint(f"id = {ACCOUNT_ID}", name="only_one"),
        CheckConstraint("theme IN ('system', 'light', 'dark')", name="known_theme"),
    )

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=False)
    name: Mapped[str]
    email: Mapped[str]
    # An Argon2 hash, which carries its own salt. Never the password.
    password_hash: Mapped[str]
    theme: Mapped[str] = mapped_column(server_default="system")
    time_zone: Mapped[str | None]
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )


class SignInRow(Base):
    """One browser that is signed in."""

    __tablename__ = "sign_in"

    # A hash of the cookie's token, so a copy of the database cannot sign in.
    token_hash: Mapped[bytes] = mapped_column(primary_key=True)
    account_id: Mapped[int] = mapped_column(ForeignKey("account.id"))
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
