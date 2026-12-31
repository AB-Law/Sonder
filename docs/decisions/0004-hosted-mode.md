# 0004: hosted mode

## Problem

One server is to be run by the owner for invited people. [0003](0003-one-person-per-copy.md)
gave every copy exactly one account.

## Chosen

`SONDER_HOSTED=true` turns hosted mode on, and then a server holds many
accounts, each with its own email. Every account sees only its own things:
every query was already limited to one owner.

A copy without the setting still allows exactly one account, so 0003 stands for
those.

Sign-up in hosted mode needs a single-use invitation, made on the server with
`python -m sonder.cli.invite`. Do not put a hosted server where others can reach
it until the security check (#315) is done.

The [licence](../../LICENSE) stops other people from hosting Sonder. It does not
limit its owner, so a server the owner runs fits it unchanged.

## Rejected

A separate copy for each person: the owner would have to set up and update
every one.
