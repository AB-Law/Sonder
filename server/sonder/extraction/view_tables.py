"""The table of the "Find my views" switch, one row for each account that set it."""

from sqlalchemy import ForeignKey, Integer
from sqlalchemy.orm import Mapped, mapped_column

from sonder.accounts.service import AccountId
from sonder.database.service import Base


class ViewSwitchRow(Base):
    __tablename__ = "view_switch"

    owner_id: Mapped[AccountId] = mapped_column(
        Integer, ForeignKey("account.id"), primary_key=True
    )
    on: Mapped[bool]
