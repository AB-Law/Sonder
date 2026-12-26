# 0002: privacy and cloud AI

## Problem

A journal is private, yet linking notes needs AI.

## Chosen

- Journal and Inbox text never goes to a cloud model unless you opt in.
- Ideas and stories may use a cloud model.
- When texts are combined, the strictest setting wins.
- What AI makes from private text is as private as the text.
- Only the [AI gateway](../../server/sonder/ai_gateway/README.md) calls a model,
  so privacy is checked and tested in one place.

## Rejected

- A privacy check inside each feature: one missed check leaks private writing.
