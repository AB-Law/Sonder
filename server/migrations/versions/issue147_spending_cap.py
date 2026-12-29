"""Let a cloud call be recorded before it is made, for the spending cap."""

from alembic import op

revision: str = "issue147"
down_revision: tuple[str, ...] = ("issue146", "issue157", "issue178")

_RESULTS = "result IN ('pending', 'answered', 'invalid_answer', 'failed')"


def upgrade() -> None:
    op.drop_constraint("ck_ai_call_known_result", "ai_call")
    op.create_check_constraint("ck_ai_call_known_result", "ai_call", _RESULTS)


def downgrade() -> None:
    raise NotImplementedError("Calls recorded as pending would be refused.")
