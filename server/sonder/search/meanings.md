# What each paragraph means

Part of [search](README.md). For search by meaning, each paragraph is kept as a
list of numbers (an embedding) in the `passage_embedding` table, made by
migration
[issue152](../../migrations/versions/issue152_keep_what_each_paragraph_means.py).

| `Meanings` method | Does |
| --- | --- |
| `replace_in(session, owner, note_id, embeddings)` | Keeps these and no others |
| `forget_in(session, owner, note_id)` | Removes the note's |
| `of_note(owner, note_id)` | The numbers of each paragraph |
| `made_by_another_model(owner, model)` | The notes to make again |

The [AI queue](../extraction/README.md) fills the table with the `embed_note`
task, using only the [local model](../ai_gateway/embeddings.md). Files:
[meanings.py](meanings.py), [embedding_tables.py](embedding_tables.py) and the
pgvector column type, [vector.py](vector.py).

## Rules for whoever searches these

The table can be behind the note, because it is filled after a pause in writing.

1. Leave out removed paragraphs (those with no position).
2. Check the paragraph's [privacy](../notes/privacy.md) when you search. A
   paragraph that links to a note marked "no AI" since it was kept is still here
   until its own note is read again.
3. Compare only numbers made by the same model.

## Decisions

- A row goes with its paragraph and its note, by the database.
- Not exported: it can be made again. The worker does that as it starts, also for
  notes written or imported before, and after the model changes.
- The column takes any length, so another model needs no migration. There is no
  index: comparing every row is fast enough for one person's notes.
- A note is embedded whole after each change, not paragraph by paragraph.
