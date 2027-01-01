# Embeddings

Part of the [AI gateway](README.md). An embedding is a list of numbers that
stands for what a paragraph means. Paragraphs that mean similar things get
similar numbers, so a search for "wanting power" can find "ambition".

`AiGateway.embed(owner, AiRequest)` returns `Embeddings`: the model's name and
the numbers for each paragraph asked for. Storing and searching them is not
part of the gateway.

`AiGateway.embed_query(owner, words)` does the same for the words typed into
[search](../search/by-meaning.md), which are not in any note.

## Rules that must stay true

1. Embedding text goes to no company unless the account picks a
   [cloud search model](cloud-search.md), and then only paragraphs a cloud may
   read and the words typed into search.
2. One paragraph marked "no AI" refuses the whole request.
3. The server is checked as the [local model](local-model.md) is: your own
   address, and Ollama saying that it runs here, or your tick that it does.
4. While Ollama or the model is missing, the caller gets
   `ModelUnavailableError` and tries later.

## Decisions

- A [hosted server](../../../hosting/README.md) runs its own Ollama with
  `bge-m3`, for every account. It has no way to the internet.
- The server you chose is used if it has `bge-m3` under any name, else the
  Ollama that the computer's settings name.
- One model, `bge-m3`, for every account and every note. Numbers from two
  models cannot be compared, and stricter notes must stay local anyway.
- It was picked for handling many languages. It has not been run on the sample
  notes: that needs the real model.
- A paragraph longer than the model reads (8,192 tokens) is an error, never cut.
- Each request is recorded in `ai_call`, like any other call, with no text.
- The embedder is held apart from the model providers, so the rules that choose
  between cloud and local cannot reach it.

## Tests

[test_embeddings.py](../../tests/ai_gateway/test_embeddings.py) covers what is
refused and recorded, and
[test_ollama_embedder.py](../../tests/ai_gateway/test_ollama_embedder.py) talks
to a pretend Ollama.
