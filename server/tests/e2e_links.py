"""Links many made-up notes to one in the browser tests' database, some as AI's.

Used by web/e2e/explore.spec.ts, which has no model to make AI's links:
`python -m tests.e2e_links fill NOTE COUNT`, and `clear NOTE` to take away every
note that links to it, so that later tests do not see them.
"""

import json
import sys
from uuid import UUID, uuid4

from sqlalchemy import Connection, create_engine, text

from sonder.database.service import sqlalchemy_url
from sonder.settings import Settings
from tests.e2e_api import DATABASE


def _fill(connection: Connection, middle: UUID, count: int) -> None:
    rows = [
        {
            "note": uuid4(),
            "version": uuid4(),
            "passage": uuid4(),
            "link": uuid4(),
            "middle": middle,
            "words": f"Made-up neighbour {number}",
            # The first is AI's, the rest are yours.
            "origin": "ai" if number == 0 else "you",
            "content": json.dumps({"type": "doc"}),
        }
        for number in range(count)
    ]
    for statement in (
        "INSERT INTO object (id, owner_id) SELECT :note, id FROM account",
        "INSERT INTO object_version (id, object_id, number, content) "
        "VALUES (:version, :note, 1, CAST(:content AS jsonb))",
        "INSERT INTO passage (object_id, id, position, text, changed_in_id) "
        "VALUES (:note, :passage, 0, :words, :version)",
        "INSERT INTO link (id, owner_id, from_id, to_id, kind, origin, review_state) "
        "SELECT :link, id, :note, :middle, 'causes', :origin, 'accepted' FROM account",
    ):
        connection.execute(text(statement), rows)


def _clear(connection: Connection, middle: UUID) -> None:
    linking = connection.execute(
        text("SELECT from_id FROM link WHERE to_id = :middle"), {"middle": middle}
    )
    notes = {"notes": [row.from_id for row in linking]}
    for statement in (
        "DELETE FROM link WHERE from_id = ANY(:notes)",
        "DELETE FROM passage WHERE object_id = ANY(:notes)",
        "DELETE FROM object_version WHERE object_id = ANY(:notes)",
        "DELETE FROM object WHERE id = ANY(:notes)",
    ):
        connection.execute(text(statement), notes)


def main(command: str, middle: UUID, count: int) -> None:
    url = sqlalchemy_url(Settings().database_url).set(database=DATABASE)
    engine = create_engine(url)
    with engine.begin() as connection:
        # Skips the database's row checks, which take a minute at this size.
        connection.execute(text("SET LOCAL session_replication_role = replica"))
        if command == "fill":
            _fill(connection, middle, count)
        else:
            _clear(connection, middle)
    engine.dispose()


if __name__ == "__main__":
    action, note = sys.argv[1], UUID(sys.argv[2])
    main(action, note, int(sys.argv[3]) if action == "fill" else 0)
