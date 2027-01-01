#!/usr/bin/env bash
# Downloads a model into the volume that Ollama reads, unless it is there.
# Run by compose.hosted.yaml, in a container of its own: see README.md.
set -euo pipefail

model="$1"

ollama serve >/tmp/ollama.log 2>&1 &

for _ in $(seq 60); do
  if ollama list >/dev/null 2>&1; then
    break
  fi
  sleep 1
done

# A model already there is kept, so that a restart needs no internet, and the
# numbers already stored still match it.
if ollama show "$model" >/dev/null 2>&1; then
  echo "$model is already here."
  exit 0
fi

ollama pull "$model"
