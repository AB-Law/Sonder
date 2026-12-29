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
3. A module uses only modules in the layers below it, through `service.py` or a
   `*_service.py` file.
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

Do not work at the same time on tasks that change the same part of the app: the
same module in `server/sonder` or the same screen in `web/src`. Do the second
after the first is merged.

Start your branch name with the issue number. If you stop work on a task, remove
your claim.

## Database migrations

Both agents may have an unmerged migration at the same time, but not for the same
table.

- In your claim comment, list the tables your migration creates or changes, for
  example `Migration: object, link`. A foreign key that only points at a table
  does not change it.
- If a claimed task or open pull request already lists one of your tables, the
  earlier claim goes first. Wait until it is merged.
- Name the migration after your issue:
  [how to add one](server/migrations/README.md).
- Never change a migration's place because another merged first. Migrations run
  side by side.

## Avoid merge conflicts

- Put a new thing in new files named after it: `findings.py`, `reading.md`,
  `test_findings.py`. Do not start a `schemas.py`, or fill in a module README's
  placeholder, that another task could be writing too.
- A new feature does not edit its module's `service.py`: it has a public file of
  its own, `<feature>_service.py`, which other modules may import as they do
  `service.py`. Its routes go in their own file in `server/sonder/api/features`.
- A new table goes in your module's file in
  `server/tests/library/holdings`, with what writes a row in it.
- Do not add to a list that every task edits, such as a list of files or routes
  in a README. Say it in the new file's first line instead.
- Two tasks in the same module clash whoever runs them, including two of your
  own. Do the second after the first is merged.

## The web API client is not committed

`web/src/api/generated` is made from the server code whenever the web app is
run, built or checked. Never commit it.

On a branch that still changes those files, merging `origin/main` reports
"modify/delete" conflicts for them. Drop them and finish the merge:

```sh
git rm -r --cached web/src/api/generated
# fix any other conflicts, then
git commit
```

## Before and after opening a pull request

- Before you open it, merge the latest `origin/main` and rerun the checks.
- After any merge to `main`, check your own open pull requests. Fix conflicts and
  two migration heads without being asked.
- Fix the Semgrep findings (the `semgrep-cloud-platform/scan` check) before you
  say a pull request is ready.
