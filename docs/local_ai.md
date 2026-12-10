# Local AI setup and operation

The selected provider is downloaded **Ollama `qwen3:8b`**. The CLI and UI require local inference, with no API key or paid fallback. The earlier optional remote adapter is retained outside this selected path. Recorded evaluation used Ollama **0.40.19**, model digest `500a1f067a9f782620b40bee6f7b0c89e17ae61f686b92c24933e4ca4b2b8b41`, quantization `Q4_K_M`, on macOS arm64. The model inventory reported 5,225,388,164 bytes; memory also needs context/working buffers. Minimum RAM and other platforms have not been verified.

## Install and start

Install Ollama using the [official download page](https://ollama.com/download/mac). This workspace has `/Applications/Ollama.app`; another installation may expose `ollama` in PATH. Weights are managed separately from the project, normally under `~/.ollama/models` on macOS, and must not be bundled. See [Ollama's model-storage documentation](https://docs.ollama.com/faq#where-are-models-stored). Installation/download needs internet; inference with the selected downloaded model uses the local runtime.

After [installing/configuring the Python project](../README.md), open terminal A at the project root:

```bash
sh scripts/start_ollama.sh
```

Leave this foreground server running. The script sets `OLLAMA_NO_CLOUD=1` and `OLLAMA_HOST=127.0.0.1:11434`, then runs `ollama serve`, falling back to the macOS application binary if it is not in PATH. Cloud disabling needs a server restart; an already-running GUI instance does not inherit the script's environment. These settings follow [Ollama's local-only configuration](https://docs.ollama.com/faq#how-do-i-disable-ollamas-cloud-features), checked 2 December 2026. The inventory endpoint does not independently attest to this environment setting.

In terminal B, download the model once and inspect the installed inventory:

```bash
ollama pull qwen3:8b
ollama list
```

If the command is absent from PATH on macOS:

```bash
/Applications/Ollama.app/Contents/Resources/ollama pull qwen3:8b
/Applications/Ollama.app/Contents/Resources/ollama list
```

These are [official CLI operations](https://docs.ollama.com/cli). A model tag may change after a later pull. Current identity is recorded in new runs; compare its digest with saved evidence before claiming identical model reproduction. Do not repeatedly pull a tag merely to rerun an existing benchmark.

## Project configuration

Copy `.env.example` to a private `.env` on a fresh checkout; preserve any existing file. Selected values are:

```dotenv
LLM_PROVIDER=ollama
MODEL_NAME=qwen3:8b
OLLAMA_BASE_URL=http://127.0.0.1:11434
OLLAMA_CONTEXT_LENGTH=16384
OLLAMA_THINK=false
REPEATED_CLAIMS_THRESHOLD=3
REQUEST_TIMEOUT_SECONDS=120
TOTAL_TIMEOUT_SECONDS=300
MAX_RETRIES=1
MAX_CORRECTIONS=1
MAX_OUTPUT_TOKENS=4096
```

No key is needed. A retained `OPENAI_API_KEY` value is ignored by the local provider and never sent to Ollama; do not include it in reports. Environment variables override `.env`. Run from the root or use CLI `--env-file /absolute/project/.env` and absolute input paths. Legacy code-only Settings defaults select the optional remote provider and shorter timeouts, so use explicit local configuration.

```bash
.venv/bin/python -m claim_triage check-setup --require-api-config
```

Despite the legacy flag name, this is an offline presence/configuration check; it makes no request. It cannot establish model availability. For actual inference, with the server and weights ready:

```bash
.venv/bin/python -m claim_triage triage --case data/cases/case_3.json
```

The [CLI guide](cli.md) covers JSON output, new export filenames, explicit threshold overrides and exit codes. The [UI guide](streamlit.md) covers the form and downloads. The development helper `.venv/bin/python evaluation/smoke_llm.py` also performs real local inference and writes a unique integration record; it is not needed to read existing results. Both completed and degraded attempts are retained. `generation_mode="live_llm"` means real model execution, even when offline/local; inspect provider/status, not that label alone.

## Stop and restart

| Goal | Steps | What remains |
|---|---|---|
| Stop the project UI | Press Ctrl+C in the Streamlit terminal. | Ollama may still run; weights remain downloaded. |
| Stop the script-started Ollama server | Wait for an active claim to finish, then press Ctrl+C in terminal A. | Files and weights remain; new assessments cannot use the stopped server. |
| Stop the macOS GUI server | Use the Ollama menu-bar icon and choose Quit. | Closing a chat window alone may leave the server running. |
| Restart the selected local server | From the project root run `sh scripts/start_ollama.sh` again. | No repeat download is needed if `qwen3:8b` is still installed. |
| Unload only the model | Run `ollama stop qwen3:8b` (or use the full binary path). | Frees model residency; server stays available and reloads it on a later request. |

`ollama ps` lists currently loaded models, whereas `ollama list` lists installed models. `ollama stop` is not a server shutdown command; these distinctions follow the [official CLI reference](https://docs.ollama.com/cli). After a reboot, start the server before running a claim. This documentation step does not stop/restart the user's running services.

## Troubleshooting

| Symptom | Action and expected behavior |
|---|---|
| `ollama: command not found` | Use the full macOS binary path above or install/add the official CLI to PATH. The project startup script already has the macOS fallback. |
| Address/port 11434 already in use | Quit the known GUI instance or Ctrl+C the server you started, then restart using the script. Do not assume another server inherited local-only settings. |
| Selected model missing/invalid inventory | Pull the exact configured local tag with the server running; check `ollama list` and `MODEL_NAME`. Missing/invalid inventory is a hard CLI error, not a completed assessment. |
| Unavailable runtime / exit 5 | Start the server. A recoverable connection failure may export an explicit Low/1 deterministic fallback; no cloud request follows. |
| Exit 5 after model calls | Inspect fallback reason, call validation codes and input evidence. Conservative consistency/context checks can reject text; Low/1 is a degraded status, not model success. |
| Context budget exceeded | Use a shorter relevant claim/document description or review context capacity on the machine. No silent truncation occurs. The byte estimate can reject text that would fit. Configuration changes need new evaluation evidence. |
| First request slow / timeout | Model loading, context and other hardware activity affect performance. Inspect current settings and request traces; do not infer a hardware guarantee from the saved latency figures. |
| Stale `.env` settings appear ignored | Check exported provider/model settings without printing secrets; environment variables take precedence. The CLI and UI support only the local selected provider. |
| Export fails / exit 4 | Use distinct fresh result/audit paths on a filesystem supporting hard links; preserve existing exports. The model may already have finished before an export error. |

## Current implementation and evidence

The adapter uses native `/api/chat`, a trusted system instruction and separate untrusted JSON, JSON Schema output, no tools, temperature zero and thinking disabled. HTTP redirects and environment proxies are disabled, and configured URLs must use loopback. Interpretation v7 uses narrative/document-description evidence only and explicit presence/denial/unresolved labels. Explanation v7 returns four fields; Python prefixes the computed route, maps confidence score and attaches application-owned references. Reliability is 3.1.0 with `application_checked_sources_v2`.

Thinking remains disabled under the selected configuration. Earlier one-case development comparisons were not a repeated benchmark; all original artifacts remain historical evidence. Current conclusions come from [41 final repeated/challenge workflows](../reports/test_results.md): 35 completed, six degraded, 41 policy matches and 27 combined targeted passes. That report details remaining extraction/prose concerns. Token counts are native Ollama measurements, not another provider's billable usage. Local API fees are zero; electricity, hardware, labor and total operating cost remain unmeasured.

See [integration](llm_integration.md), [reliability](reliability.md), [assumptions](assumptions.md) and [limitations](limitations.md) for scope. A schema-valid answer, exact quote or stable route does not establish every generated assertion as true.
