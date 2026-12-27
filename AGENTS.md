# Instructions for AI agents

Start at [README.md](README.md), follow the link to the module you are changing,
and read its rules and decisions before you edit.

## Commands

- `make setup` installs everything.
- `make check` must pass before every commit.
- `make db` then `make test-integration` for anything that touches the database.

## Hard rules

1. Journal and Inbox text never goes to a cloud AI without the user's opt-in.
2. Only `ai_gateway` calls an AI model.
3. A module uses only modules in the layers below it, through `service.py`.
4. No `Any` and no `cast()`. Convert data to a type where it enters.
5. No `utils.py` or `helpers.py`. Split files by responsibility.
6. Update the module README in the same commit as a change to a rule, decision
   or public function.
7. An exception to a limit needs a comment with the reason, for that one rule.
8. Everything a user writes has an owner. A new table holding user content has
   `owner_id`, or a required link to a row that has one. Every query on it is
   limited to one owner, and a test shows that another account cannot read or
   change it.

## Work from an issue

Read, in this order:

1. The task issue and its comments.
2. Its parent feature, then that feature's parent epic.
3. The README of each module you will change.

Do one task per pull request and write `Closes #<number>` in its description.
The task is done when the issue's "Done when" is true, `make check` passes
(plus `make test-integration` if you touch the database) and the module README
is up to date.

## Claim the task first

Two agents, Agent A and Agent B, work here at the same time, and both do backend
and web. The owner tells you which one you are. If you do not know, ask.

Do not start a task that has any of these:

- an open blocker (an issue under "Blocked by")
- a `Claimed by Agent A` or `Claimed by Agent B` label or comment
- a branch or pull request for it

To claim a free task:

1. Add the label `Claimed by Agent <your letter>` and a comment with the same
   words. If you cannot add the label, the comment is the claim.
2. Wait a minute, then read the comments again.
3. If the other agent claimed it first, remove your label and comment, and pick
   another task.

Only one open task, across both agents, may add a database migration. If your
task needs one, say so in your claim comment. If another claimed task or open
pull request already has one that is not merged, pick a different task.

Start your branch name with the issue number. If you stop work on a task, remove
your claim.
