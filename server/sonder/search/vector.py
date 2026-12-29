"""The pgvector column type: a list of numbers, of any length."""

from sqlalchemy import Dialect
from sqlalchemy.types import TypeDecorator, UserDefinedType

Numbers = tuple[float, ...]


class _PgVector(UserDefinedType[str]):
    cache_ok = True

    def get_col_spec(self, **_: object) -> str:
        return "vector"


class Vector(TypeDecorator[Numbers]):
    """pgvector reads and writes text such as `[1.0,2.5]`."""

    impl = _PgVector
    cache_ok = True

    def process_bind_param(self, value: Numbers | None, dialect: Dialect) -> str | None:
        return None if value is None else f"[{','.join(map(repr, value))}]"

    def process_result_value(self, value: object, dialect: Dialect) -> Numbers | None:
        if not isinstance(value, str):
            return None
        return tuple(float(number) for number in value.strip("[]").split(","))
