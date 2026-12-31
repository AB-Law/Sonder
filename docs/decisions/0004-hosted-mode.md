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

Sign-up in hosted mode is not yet limited to invited people. Do not put a hosted
server where others can reach it until invitations (#309) and the security
check (#315) are done.

The licence's rule against hosting is the owner's to change, and this record
does not change it.

## Rejected

A separate copy for each person: the owner would have to set up and update
every one.
