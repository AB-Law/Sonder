"""The tables of the folder import: the last run, and which files came in."""

from datetime import datetime
from uuid import UUID

from pydantic import JsonValue
from sqlalchemy import DateTime, ForeignKey, Index, Integer
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from sonder.accounts.service import AccountId
from sonder.database.service import Base


class ImportRunRow(Base):
    """An account's last import. A new one takes its place."""

    __tablename__ = "import_run"

    owner_id: Mapped[AccountId] = mapped_column(
        Integer, ForeignKey("account.id", ondelete="CASCADE"), primary_key=True
    )
    run_id: Mapped[UUID]
    state: Mapped[str]
    # An ImportReport, as JSON.
    report: Mapped[dict[str, JsonValue]] = mapped_column(JSONB)


class ImportedFileRow(Base):
    """A file that came in. It holds no words and no names, only fingerprints."""

    __tablename__ = "imported_file"
    __table_args__ = (Index(None, "owner_id", "name_hash"),)

    owner_id: Mapped[AccountId] = mapped_column(
        Integer, ForeignKey("account.id", ondelete="CASCADE"), primary_key=True
    )
    path_hash: Mapped[str] = mapped_column(primary_key=True)
    name_hash: Mapped[str]
    sha256: Mapped[str]
    # No foreign key: a note you delete stays remembered, so it stays deleted.
    note_id: Mapped[UUID]
    run_id: Mapped[UUID]
    added: Mapped[bool]
    journal: Mapped[bool]
    imported_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
