# The review queue

Part of the [graph module](README.md). It lists what there is to decide and what
was decided, on top of [merging](merging.md).

## Public functions

All from [review_service.py](review_service.py). Each takes the owner.

| Function | Does |
| --- | --- |
| `ReviewQueue.waiting` | A card for each open question, oldest first |
| `ReviewQueue.decided` | Your answers and merges by hand, newest first |
| `ReviewQueue.mergeable` | The items that can be merged by hand |
| `EditedAnswers.approve_as_new_name` | Merges under the newer name |
| `EditedAnswers.approve_other_note` | Links another note, rejects the asked |
| `EditedAnswers.unpick` | Undoes that, and asks again |

Endpoints: [api/features/review.py](../api/features/review.py).

## Rules that must stay true

1. A card shows only the owner's notes, and only of one world.
2. Picking a note of another world is refused.

## Tests

[test_review.py](../../tests/graph/test_review.py) and
[the endpoints](../../tests/api/test_review.py).
