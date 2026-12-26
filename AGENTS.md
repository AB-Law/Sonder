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
