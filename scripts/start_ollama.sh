#!/bin/sh
# Keep inference on loopback and disable cloud features for every launch.
set -eu
OLLAMA_NO_CLOUD=1
OLLAMA_HOST=127.0.0.1:11434
export OLLAMA_NO_CLOUD OLLAMA_HOST
if command -v ollama >/dev/null 2>&1; then
    exec ollama serve
fi
exec /Applications/Ollama.app/Contents/Resources/ollama serve
