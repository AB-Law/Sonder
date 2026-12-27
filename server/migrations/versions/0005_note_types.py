"""Add note types, their fields and the values notes hold."""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0005"
down_revision: str | None = "0004"


def _create_note_type() -> None:
    op.create_table(
        "note_type",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("owner_id", sa.Integer(), nullable=False),
        sa.Column("name", sa.String(), nullable=False),
        sa.PrimaryKeyConstraint("id", name="pk_note_type"),
        sa.UniqueConstraint("owner_id", "name", name="uq_note_type_owner_id_name"),
        sa.UniqueConstraint("owner_id", "id", name="uq_note_type_owner_id_id"),
        sa.ForeignKeyConstraint(
            ["owner_id"], ["account.id"], name="fk_note_type_owner_id"
        ),
    )


def _create_field_definition() -> None:
    op.create_table(
        "field_definition",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("type_id", sa.Uuid(), nullable=False),
        sa.Column("position", sa.Integer(), nullable=False),
        sa.Column("name", sa.String(), nullable=False),
        sa.Column("kind", sa.String(), nullable=False),
        sa.Column("choices", postgresql.JSONB(), nullable=False),
        sa.PrimaryKeyConstraint("id", name="pk_field_definition"),
        sa.UniqueConstraint("type_id", "name", name="uq_field_definition_type_id_name"),
        sa.ForeignKeyConstraint(
            ["type_id"], ["note_type.id"], name="fk_field_definition_type_id"
        ),
    )


def _create_field_value() -> None:
    op.create_table(
        "field_value",
        sa.Column("object_id", sa.Uuid(), nullable=False),
        sa.Column("field_id", sa.Uuid(), nullable=False),
        sa.Column("value", postgresql.JSONB(), nullable=False),
        sa.PrimaryKeyConstraint("object_id", "field_id", name="pk_field_value"),
        sa.ForeignKeyConstraint(
            ["object_id"], ["object.id"], name="fk_field_value_object_id"
        ),
        sa.ForeignKeyConstraint(
            ["field_id"], ["field_definition.id"], name="fk_field_value_field_id"
        ),
    )


def _give_objects_a_type() -> None:
    op.add_column("object", sa.Column("type_id", sa.Uuid(), nullable=True))
    op.create_foreign_key(
        "fk_object_owner_id_type_id",
        "object",
        "note_type",
        ["owner_id", "type_id"],
        ["owner_id", "id"],
    )


def upgrade() -> None:
    _create_note_type()
    _create_field_definition()
    _create_field_value()
    _give_objects_a_type()


def downgrade() -> None:
    raise NotImplementedError("Dropping these tables would delete your writing.")
