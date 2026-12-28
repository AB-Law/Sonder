# Choosing between two versions

Part of the [notes module](README.md).

## The files

- [conflict_service.py](conflict_service.py): `Conflicts.waiting` gives the next
  pair, and `Conflicts.choose` records which one to keep.
- [conflict_repository.py](conflict_repository.py): finds the pair.
- [conflict_tables.py](conflict_tables.py): the `conflict_choice` table, made by
  migration [issue56](../../migrations/versions/issue56_conflict_choices.py).

## Rules that must stay true

1. A choice removes nothing. Both texts stay in the history.
2. A choice about a pair that has since changed is refused.
3. The same choice sent twice changes nothing.

## Decisions

- A version waits for a choice when no later one was written from it, it was not
  chosen about, and it reads differently from the latest. So a conflict is found
  whether or not the device that caused it was told.
- Keeping the latest only records the other. Keeping the other also saves its
  text again as the newest, as a restore does.
- Writing on from a version already chosen about starts a new conflict.
- The choices are exported, so an import does not ask again.

## Tests

[test_conflicts.py](../../tests/notes/test_conflicts.py) covers both choices,
repeats, outdated pairs and a second account. SAVE-4 is in
[conflict.spec.ts](../../../web/e2e/conflict.spec.ts).
