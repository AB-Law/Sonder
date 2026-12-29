# The local model

[Ollama](https://ollama.com/download) is a free program that runs AI models on
your own computer. Sonder sends it the text that must stay private.

## Set it up

1. Install Ollama from <https://ollama.com/download>.
2. Switch its cloud models off. Either put this in `~/.ollama/server.json`
   (`~` is your user folder):

   ```json
   { "disable_ollama_cloud": true }
   ```

   or set the environment variable `OLLAMA_NO_CLOUD=1`. Restart Ollama. Its log
   then says `Ollama cloud disabled: true`.
3. Download the model: `ollama pull gemma4:12b`.
4. Download the one for [search by meaning](embeddings.md):
   `ollama pull bge-m3`.

## Docker on Linux

Docker Desktop on Windows and Mac reaches Ollama with no changes. On Linux,
Ollama listens only to the computer itself, so containers cannot reach it.

1. Run `systemctl edit ollama.service` and add:

   ```ini
   [Service]
   Environment="OLLAMA_HOST=172.17.0.1:11434"
   ```

2. Run `systemctl daemon-reload` and `systemctl restart ollama`.
3. From now on, type `OLLAMA_HOST=172.17.0.1:11434 ollama pull gemma4:12b`, and the same for
   `bge-m3`.

`172.17.0.1` is Docker's usual address for the computer; check yours with
`ip addr show docker0`. A firewall may also need to allow port 11434 from Docker.
Do not use `0.0.0.0`: it opens Ollama to your whole network.

If you run Sonder without Docker, set `SONDER_OLLAMA_URL` to the same address.

## Approved models

| Name | Download | |
| --- | --- | --- |
| `gemma4:12b` | about 8 GB | The default. Leaves room on a 16 GB graphics card |
| `gpt-oss:20b` | about 14 GB | Set `SONDER_OLLAMA_MODEL` to use it |

Sizes come from Ollama's library in December 2026. Neither model has been tried
with Sonder yet, so their speed and quality here are unknown.

A model is added to the list in [local_models.py](local_models.py), by its exact
name, after checking that it runs on your own computer.

## Which one is used

The one chosen on the AI settings screen, else `SONDER_OLLAMA_MODEL`, else the
default. A job must get it from `LocalSettings.local_model(owner)`;
[local_settings.py](local_settings.py) keeps the choice, in `ai_setting`
(migration [issue149](../../migrations/versions/issue149_local_model.py)).
The screen's status check asks Ollama about the model and sends no text.

## How private text is kept here

- A name that is not on the list is refused, including every `-cloud` model.
- The address must be your own computer or network: `localhost`, a private
  number such as `192.168.1.20`, or a one-word name such as a Docker service.
- Before any text is sent, Ollama is asked where the model runs, because a cloud
  model can be copied under another name. If it cannot say, nothing is sent.
- The request names the model as `gemma4:12b:local`, so Ollama itself refuses to
  pass it on.
- Proxy settings are ignored and redirects are not followed.

## Decisions

- Ollama's own API, not its OpenAI-style one, which cannot set how much text a
  model reads. Sonder asks for 16,384 tokens; longer text is an error, never cut.
- Thinking is off, and an answer is at most 4,000 tokens, so that a model cannot
  loop for minutes. A model that cannot switch thinking off, such as `gpt-oss`,
  uses its lowest level. A cut-off answer counts as one the model got wrong.
- If Ollama is off, busy, or lacks the model, the caller gets
  `ModelUnavailableError` and tries later. It is never sent to the cloud.
