# Comparing other models

A model in [LM Studio](https://lmstudio.ai) or at OpenAI can be scored too. The
app itself does not use these; only the made-up notes reach them.

```sh
cd server
uv run python -m evals --model lmstudio --name qwen/qwen3.5-9b
uv run python -m evals --model openai            # or --name another-model
uv run python -m evals.connections --model openai
```

`bge-m3` can run in LM Studio instead of Ollama. Add `--embed-name` with its
name there to `python -m evals`, `--model search` or
`python -m evals.space_suggestion`. The app itself still runs it through Ollama.

Add `--url http://localhost:PORT/v1` if LM Studio is not on port 1234. For
OpenAI, put `OPENAI_API_KEY=...` in `.env` in the top folder; each run costs
money and prints about how much. Related notes are only scored with `--related` or
`--embed-name`.

[Back to AI scoring](README.md)
