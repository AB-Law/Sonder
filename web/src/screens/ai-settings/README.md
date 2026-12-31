# AI settings

Settings, then AI, at `#preferences/ai`, after the
[design](../../../../docs/design/screens/ai/settings.html): your own model, the
cloud keys, which cloud model to use, the monthly limit, the switch for finding
your views with its cost, and the AI work that is
waiting or has failed.

## The files

- [AiSettingsScreen.tsx](AiSettingsScreen.tsx): the screen and its states.
- [LocalSection.tsx](LocalSection.tsx), [KeysSection.tsx](KeysSection.tsx),
  [CloudChoice.tsx](CloudChoice.tsx), [LimitSection.tsx](LimitSection.tsx) and
  [JobsSection.tsx](JobsSection.tsx): one section each.
- [OwnModelFields.tsx](OwnModelFields.tsx), [ownModelForm.ts](ownModelForm.ts),
  [useOwnModel.ts](useOwnModel.ts) and [ownModelWords.ts](ownModelWords.ts): the fields, values and words of
  "Your own model".
- [KeyRow.tsx](KeyRow.tsx) and [KeyDialog.tsx](KeyDialog.tsx): one company's key.
- [aiSettingsApi.ts](aiSettingsApi.ts) and
  [useAiSettings.ts](useAiSettings.ts): the calls and what is shown.
- [aiWords.ts](aiWords.ts): names, money and reasons in words.

## Rules that must stay true

1. A key is typed in one password box and is never shown again.
2. The cloud model and the limit are offered only once a key is saved.
3. Changing the address or model name clears "runs on my own computer".

## Decisions

- The result of a key test is not stored, so a refused key is said on its row
  until you leave the screen.
- Why a job waits is worked out from the local model and the limit. The job
  itself does not say which model it will use.
- "Read everything again" has a screen of its own: [rebuild](rebuild/README.md).

## Tests

[AiSettingsScreen.test.tsx](AiSettingsScreen.test.tsx), and
[ai-settings.spec.ts](../../../e2e/ai-settings.spec.ts) in a real browser.
