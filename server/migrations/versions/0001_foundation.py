"""Turn on pgvector and create the job queue's tables."""

from pathlib import Path

from alembic import op

revision: str = "0001"
down_revision: str | None = None

# A saved copy of the job queue's schema, so that this migration always does the
# same thing, even after the library is upgraded.
JOB_QUEUE_SQL = Path(__file__).parents[1] / "sql/job_queue_procrastinate_3_12_0.sql"


def upgrade() -> None:
    op.execute("CREATE EXTENSION IF NOT EXISTS vector")
    op.get_bind().exec_driver_sql(
        JOB_QUEUE_SQL.read_text(encoding="utf-8"),
        execution_options={"no_parameters": True},
    )


def downgrade() -> None:
    raise NotImplementedError("Restore a backup to go back past the first migration.")
