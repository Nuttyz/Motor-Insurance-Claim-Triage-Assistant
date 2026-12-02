# Local AI setup

The selected provider is Ollama with the downloaded `qwen3:8b` model. No API key or paid API request is needed. The existing OpenAI adapter remains optional; the service selects exactly one configured provider and never falls back to it after a local failure.

## Install and start

Install the official macOS application from [Ollama](https://ollama.com/download/mac). This workspace uses the application installed at `/Applications/Ollama.app`. Model weights are stored by Ollama outside the repository, normally under `~/.ollama/models`; do not include them in the submission archive.

Start the local server from the project folder, leaving its terminal open:

```bash
sh scripts/start_ollama.sh
```

The script sets `OLLAMA_NO_CLOUD=1` and binds to `127.0.0.1:11434`. If that address is already in use, use the existing server only after confirming its configuration, or stop it and restart with this script. Stop the script with Ctrl+C. After a computer restart, start the server again before running inference. Opening the GUI separately does not inherit the script's environment.

In a second terminal, download the selected model once:

```bash
/Applications/Ollama.app/Contents/Resources/ollama pull qwen3:8b
```

On machines where `ollama` is in PATH, `ollama pull qwen3:8b` is equivalent. The model download is about 5.2 GB; runtime memory also includes context and working buffers. The initial download requires internet access; inference uses the local server.

## Project configuration

Use `.env.example` as the reference. Keep any existing `.env` private and set:

```dotenv
LLM_PROVIDER=ollama
MODEL_NAME=qwen3:8b
OLLAMA_BASE_URL=http://127.0.0.1:11434
OLLAMA_CONTEXT_LENGTH=16384
OLLAMA_THINK=false
REQUEST_TIMEOUT_SECONDS=120
TOTAL_TIMEOUT_SECONDS=300
MAX_RETRIES=1
MAX_OUTPUT_TOKENS=4096
```

Provider selection is explicit in `.env.example`; the legacy `Settings` default remains OpenAI for compatibility with previously documented callers. Copy/configure the example to select local inference. `OPENAI_API_KEY` is ignored by the local provider and is never sent to Ollama. Environment variables override `.env`; remove stale exported provider/model values if they disagree.

```bash
.venv/bin/python -m claim_triage check-setup --require-api-config
.venv/bin/python evaluation/smoke_llm.py
```

For normal single-case use, `python -m claim_triage triage --case data/cases/case_2.json` now runs the same local service with readable or JSON output and optional result/audit exports. See [CLI instructions](cli.md). The smoke helper remains a separate integration-development tool.

Despite the legacy flag name, `--require-api-config` only checks the selected provider's settings: Ollama requires a model name, not a key. It makes no requests. The smoke runner defaults to Ollama, verifies the selected model appears in the local inventory with a size/digest, and then performs real inference. It saves a successful run only after both stages and all output validation pass. Its artifact includes the Ollama version, model digest/details, configured context/thinking settings, actual model-call traces, reported token counts, and measured latency. `provider_requests` counts generation attempts, excluding version/inventory HTTP checks.

The application contract calls real model execution `generation_mode="live_llm"` for both local and remote inference. This does not imply an internet connection; inspect `metadata.provider` and `provider_configuration` to distinguish them.

## Implementation and limits

`ollama_provider.py` calls native `/api/chat`, with a trusted system message, separate untrusted claim JSON, JSON Schema format, `stream=false`, temperature 0, and bounded output/context. The service retains evidence validation, deterministic policy decisions, confidence checks, application-owned metadata, and human review. HTTP redirects and environment proxies are disabled; configured local URLs must use a loopback host. The server's local-only setting supplies the additional protection against cloud-backed model routing.

The local wire contracts use named observation/reference slots, then convert to the common contracts and undergo all existing validation. Evidence choices are exact pointer/full-leaf-quote pairs derived from the supplied claim; this prevents invented pointers/quotes but does not establish semantic relevance. Source and interpretation IDs use separate enums, and the reasoning source rule is constrained to the actual computed routing ID. These are generation constraints, not post hoc repair of a failed result. Earlier drafts with duplicate observations, incorrect offsets, or invented references failed closed. One attempted ordered-array schema was rejected by the runtime and replaced with named reference slots.

Thinking remains disabled by default. A measured case-1 comparison completed in about 31 seconds without thinking and 85 seconds with thinking. Thinking removed an irrelevant police-report statement but remained overly cautious about confidence. On case 2 it exhausted the output budget during interpretation and produced an incomplete response. These development checks are not a repeated benchmark and do not justify enabling thinking globally.

The first completed non-thinking case-1 output has correct routing/missing-item fields but an incorrect extra police-report implication in prose. The thinking comparison also contains questionable confidence rationale and generic discrepancy wording. Treat these as incomplete/risky explanations, not clean passes. Broader evaluation and semantic consistency improvements remain required even when structural and citation validation succeeds.

Missing server/model, malformed JSON, incomplete generation, unexpected model/tool output, and invalid grounding do not create a completed AI result. Only transient transport/server failures receive the existing bounded retry. A valid JSON object is not proof of a correct interpretation.

Context limits and performance need measurement on each machine. These settings target the short supplied fixtures; very long inputs need explicit token-budget/truncation checks in the broader reliability milestone. Do not claim every contract-sized input fits the local context. Report Ollama's token counts as local runtime measurements, not OpenAI billing-equivalent usage. Local inference has no API fees but uses electricity, memory, storage, and time.

See [Ollama's structured outputs](https://docs.ollama.com/capabilities/structured-outputs), [chat API](https://docs.ollama.com/api/chat), and [local-only configuration](https://docs.ollama.com/faq#how-do-i-disable-ollamas-cloud-features).
