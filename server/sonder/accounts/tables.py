"""The tables for your account and the places where you are signed in."""

from datetime import datetime

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    Identity,
    Index,
    UniqueConstraint,
    false,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column

from sonder.database.service import Base


class AccountRow(Base):
    """One person. A copy that is not hosted has at most one row."""

    __tablename__ = "account"
    __table_args__ = (
        UniqueConstraint("email"),
        CheckConstraint("theme IN ('system', 'light', 'dark')", name="known_theme"),
    )

    id: Mapped[int] = mapped_column(Identity(), primary_key=True)
    name: Mapped[str]
    email: Mapped[str]
    # An Argon2 hash, which carries its own salt. Never the password.
    password_hash: Mapped[str]
    theme: Mapped[str] = mapped_column(server_default="system")
    time_zone: Mapped[str | None]
    # Whether the schedule shows beside the daily page.
    schedule_shown: Mapped[bool] = mapped_column(server_default=false())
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


class InvitationRow(Base):
    """One sign-up that may still be made on a hosted server."""

    __tablename__ = "invitation"

    # A hash of the code, so a copy of the database cannot sign up.
    token_hash: Mapped[bytes] = mapped_column(primary_key=True)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class SignInAttemptRow(Base):
    """One password or invitation that was tried and not proved right."""

    __tablename__ = "sign_in_attempt"
    __table_args__ = (Index(None, "subject"),)

    id: Mapped[int] = mapped_column(Identity(), primary_key=True)
    # A hash of what the try was for, such as an email and where it came from.
    subject: Mapped[bytes]
    at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
