# AI settings

Settings, then AI, at `#preferences/ai`. First, where AI runs: "On my computer"
(the default) or "In the cloud". Only that choice's settings follow. A hosted
server shows no choice. Finding your views, reading everything again and the
waiting or failed work sit below in both.

## The files

- [AiSettingsScreen.tsx](AiSettingsScreen.tsx): the screen and its states.
- [WhereSection.tsx](WhereSection.tsx) and [whereWords.ts](whereWords.ts): the
  choice, and what it means for your notes.
- [CloudSection.tsx](CloudSection.tsx): the service, its key, model and
  [limit](LimitSection.tsx), or a server of your own that is online.
- [SearchModelSection.tsx](SearchModelSection.tsx): bge-m3 or an OpenAI model for
  search by meaning, in the cloud only.
- [PrivateSection.tsx](PrivateSection.tsx): what happens to the notes and the
  search that a company never gets.
- [LocalSection.tsx](LocalSection.tsx), [OwnModelFields.tsx](OwnModelFields.tsx),
  [ownModelForm.ts](ownModelForm.ts), [useOwnModel.ts](useOwnModel.ts) and
  [ownModelWords.ts](ownModelWords.ts): the form for a model you run.
- [ViewsSection.tsx](ViewsSection.tsx), [AgainSection.tsx](AgainSection.tsx) and
  [JobsSection.tsx](JobsSection.tsx): the parts below.
- [KeyRow.tsx](KeyRow.tsx) and [KeyDialog.tsx](KeyDialog.tsx): one company's key.
- [aiSettingsApi.ts](aiSettingsApi.ts) and
  [useAiSettings.ts](useAiSettings.ts): the calls and what is shown.
- [aiWords.ts](aiWords.ts): names, money and reasons in words.

## Rules that must stay true

1. A key is typed in one password box and is never shown again.
2. The model and the limit are offered only once the chosen company has a key.
3. Changing the address or model name clears "runs on my own computer".
4. "In the cloud" says that Journal and Inbox notes are not sent.

## Decisions

- The result of a key test is not stored, so a refused key is said on its row
  until you leave the screen.
- Why a job waits is worked out from the local model and the limit. The job
  itself does not say which model it will use.
- "Read everything again" has a screen of its own: [rebuild](rebuild/README.md).

## Tests

[AiSettingsScreen.test.tsx](AiSettingsScreen.test.tsx), and
[ai-settings.spec.ts](../../../e2e/ai-settings.spec.ts) in a real browser.
