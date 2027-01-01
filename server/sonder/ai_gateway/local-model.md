# The local model

A program on your own computer, such as [LM Studio](https://lmstudio.ai) or
[Ollama](https://ollama.com/download), runs the model that reads the text that
must stay private. You choose it under Settings, then AI: the server's address,
the message type (OpenAI or Anthropic style), the model's name, a key if the
server asks for one, and how much it thinks.

With nothing chosen, Sonder uses `gemma4:12b` in Ollama, or what
`SONDER_OLLAMA_URL` and `SONDER_OLLAMA_MODEL` name.

## On a hosted server

Nobody chooses a server, or sees the address of the server's own model. The
server would otherwise call whatever address a person typed, inside its own
network. An address chosen before it was hosted is not used.

No language model is used there either, whatever the settings name: its Ollama
is for [search by meaning](embeddings.md) only, and private writing waits.

## Set up Ollama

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

From Docker, an address typed as `localhost` is read as this computer
(`SONDER_HOST_ALIAS`). If you run Sonder without Docker, set `SONDER_OLLAMA_URL` to the same address.

## How private text is kept here

- An address outside your computer and network counts as cloud. It must use
  https. It is used only once you choose your own online server under "In the
  cloud". Its model then takes the place of a company's, only for text a cloud
  may read, and the [monthly limit](spending.md) does not cover it.
- Your own computer or network is `localhost`, a private number such as
  `192.168.1.20`, or a one-word name such as a Docker service.
- Ollama says where a model runs, so it is asked before any text is sent. Cloud
  names (`-cloud`) are refused, and `:local` makes Ollama refuse to pass it on.
- Other programs cannot say. LM Studio's LM Link serves another computer's model
  on `localhost`. So private text goes to them only once you tick that the model
  runs on your own computer.
- A saved key is locked like a [company's](cloud-models.md), and is dropped when
  the address changes.
- Proxy settings are ignored and redirects are not followed.

## Decisions

- Ollama is used through its own API whatever the message type, because its
  OpenAI-style one cannot set how much text a model reads. Sonder asks for
  16,384 tokens; longer text is an error, never cut.
- Thinking is off unless you turn it on, and an answer is at most 4,000 tokens,
  so that a model cannot loop for minutes. A model that cannot switch thinking
  off uses its lowest level. A cut-off answer counts as one the model got wrong.
- If the server is off, busy, or lacks the model, the caller gets
  `ModelUnavailableError` and tries later. It is never sent to the cloud.

## The files

- [local_settings.py](local_settings.py): the choice, in `ai_server`
  (migration [issue290](../../migrations/versions/issue290_keep_the_model_server_each_account_chose.py)).
- [own_server.py](own_server.py): what a server is and the models it gives.
- [openai_style.py](openai_style.py), [anthropic_style.py](anthropic_style.py)
  and [ollama.py](ollama.py): the message types.
- [server_address.py](server_address.py): reading a typed address.
- [fixed_server.py](fixed_server.py): the refusal on a hosted server, tested by
  [test_hosted_model_server.py](../../tests/api/test_hosted_model_server.py)
  and, for search by meaning (`HOST-12`),
  [test_hosted_meaning.py](../../tests/api/test_hosted_meaning.py).
