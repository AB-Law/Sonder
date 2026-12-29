"""Which set of AI results a query reads and writes: the current one, or a new one.

Every query on a table that is in a set is narrowed here, so that none can
forget. See result_sets.md.
"""

from collections.abc import Generator
from contextlib import contextmanager
from contextvars import ContextVar
from dataclasses import dataclass
from datetime import datetime
from uuid import UUID

from sqlalchemy import (
    ColumnElement,
    DateTime,
    ForeignKey,
    ForeignKeyConstraint,
    Integer,
    UniqueConstraint,
    event,
    func,
    true,
)
from sqlalchemy.orm import (
    Mapped,
    ORMExecuteState,
    Session,
    mapped_column,
    with_loader_criteria,
)

from sonder.accounts.service import AccountId
from sonder.database.service import Base


@dataclass(frozen=True)
class _Scope:
    # None is the current set, unless `every` is true.
    set_id: UUID | None = None
    every: bool = False


_CURRENT = _Scope()

_scope: ContextVar[_Scope] = ContextVar("result_set_scope", default=_CURRENT)


def _set_for_new_rows() -> UUID | None:
    return _scope.get().set_id


class ResultSetRow(Base):
    """A new set being filled. The current set has no row of its own."""

    __tablename__ = "ai_set"
    __table_args__ = (
        UniqueConstraint("owner_id", "id"),
        # Two sets at most: the current one and one new one.
        UniqueConstraint("owner_id"),
    )

    id: Mapped[UUID] = mapped_column(primary_key=True)
    owner_id: Mapped[AccountId] = mapped_column(Integer, ForeignKey("account.id"))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )


def in_a_set() -> ForeignKeyConstraint:
    """Throwing a new set away takes its rows with it."""
    return ForeignKeyConstraint(
        ["owner_id", "set_id"], ["ai_set.owner_id", "ai_set.id"], ondelete="CASCADE"
    )


class InResultSet:
    """A table whose rows belong to a set. No set ID means the current one."""

    set_id: Mapped[UUID | None] = mapped_column(default=_set_for_new_rows)

    @classmethod
    def seen_in(cls, set_id: UUID | None) -> ColumnElement[bool]:
        """The rows that belong to the view of one set."""
        return cls.set_id.is_(None) if set_id is None else cls.set_id == set_id


@contextmanager
def _scoped(scope: _Scope) -> Generator[None]:
    token = _scope.set(scope)
    try:
        yield
    finally:
        _scope.reset(token)


@contextmanager
def working_in(set_id: UUID) -> Generator[None]:
    """Everything the graph reads and stores inside is of this new set."""
    with _scoped(_Scope(set_id=set_id)):
        yield


@contextmanager
def in_every_set() -> Generator[None]:
    """For what must reach all sets, such as deleting a note."""
    with _scoped(_Scope(every=True)):
        yield


@event.listens_for(Session, "do_orm_execute")
def _narrow_to_set(state: ORMExecuteState) -> None:
    scope = _scope.get()
    if not (state.is_select or state.is_update or state.is_delete):
        return
    for table in InResultSet.__subclasses__():
        seen = true() if scope.every else table.seen_in(scope.set_id)
        state.statement = state.statement.options(
            with_loader_criteria(table, seen, include_aliases=True)
        )
