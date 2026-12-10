# Single-case local triage CLI

The `triage` command runs actual Ollama inference through the same two-stage service used by the integration smoke runner. It accepts a `ClaimInput` JSON file, not a scenario ID or an expected answer. The selected project model is `qwen3:8b`. This command requires `LLM_PROVIDER=ollama`; it never calls OpenAI or falls back to a paid service.

## Run

Install dependencies as described in the README, configure `.env` from `.env.example`, and start Ollama in a terminal from the project folder:

```bash
sh scripts/start_ollama.sh
```

In another terminal, from that same folder:

```bash
.venv/bin/python -m claim_triage triage --case data/cases/case_2.json
```

The default output displays the seven required headings in order, the human decision boundary, confidence score/rationale, optional remarks, and run identity. `claim-triage triage ...` and `python -m claim_triage.cli triage ...` use the same entry point.

For JSON stdout and optional saved files:

```bash
.venv/bin/python -m claim_triage triage \
  --case data/cases/case_2.json \
  --format json \
  --output reports/local/my_case2.result.json \
  --audit-output reports/local/my_case2.run.json
```

Choose new filenames for each run. Existing files are not overwritten, including symbolic links. The input/config files and the two export destinations must be distinct. Parent folders are created if necessary. Both export flags are optional; without them, the command only writes the result to stdout. Result/audit files have private file permissions on the verified macOS filesystem.

`--output` saves a `TriageOutput` matching `docs/schemas/output.schema.json`, including required assessment fields, confidence detail, remarks, and run metadata. It is the same result shown on stdout.

`--audit-output` saves a separate versioned `CliRunArtifact`: the canonical input (including its provenance), the full `LLMRun` with facts/policy/call traces, and local runtime/model identity. New audits use artifact version `2.0.0`; existing `1.0.0` audits remain readable. It records Ollama version, model digest/size/quantization, input and prompt/schema hashes, effective policy, configured request limits, attempt kinds/acceptance/validation codes, reported usage, and measured pipeline latency. It does not contain environment settings or API keys. The audit validator checks input identity/hash and agreement with the selected local model. A degraded audit may have no runtime identity when preflight could not reach the server. An audit is an application record, not a signed attestation or a replay input.

Local inventory checks make two read-only HTTP calls before generation. They establish server version and that the configured model appears in local inventory with a digest and positive size. Their ten-second overall budget is separate from the service's configured claim-generation deadline. `metadata.provider_requests` and `metadata.latency_ms` describe the model workflow, excluding inventory checks and export time. The startup script supplies the local-only/cloud-disabled server configuration; the inventory endpoints do not independently attest to the server's environment.

## Configuration and overrides

Relative paths and the default `.env` are resolved from the working directory. To run from elsewhere, use absolute paths and an explicit configuration file:

```bash
claim-triage triage --case /absolute/project/data/cases/case_4.json \
  --env-file /absolute/project/.env --repeated-claims-threshold 5 --format json
```

Environment variables override the selected environment file. The explicit threshold flag overrides both for this run and does not edit the environment file. It must be a positive integer. The applied threshold is retained in result/audit policy metadata; the 12-month window and current-claim exclusion remain fixed.

The command does not change input data, load human evaluation answers, pull models automatically, start the server, or switch providers. See [Local AI setup](local_ai.md) for runtime installation, model download, and restart instructions.

## Failure behavior and exit codes

| Exit | Meaning |
|---|---|
| `0` | A validated model result was produced and any requested exports were published |
| `2` | Argument, input, or configuration error; check the structured message |
| `3` | Hard runtime/model-inventory/authentication failure or an unexpected local failure |
| `4` | Invalid export destination or export failure |
| `5` | A valid explicitly degraded deterministic result was produced and requested exports were published |
| `130` | Interrupted during inference or export |

Hard failures write a safe JSON status to stderr and return no result on stdout. Raw exceptions/provider bodies are not echoed. Validate inputs separately with `python -m claim_triage validate-claim <path>` for field diagnostics. Claim files are bounded to 1 MiB before parsing; this file limit is not a guarantee that every valid input fits the model's context window.

Recoverable failures, including an unavailable server or exhausted generation/consistency attempts, return an explicit degraded result with Low/1 confidence, a safe fallback reason, and deterministic follow-up. Text output begins with a DEGRADED banner. JSON stdout remains a valid `TriageOutput`; inspect `metadata.processing_status`, stderr status, and exit 5. Such results may still be exported. Supported specialist routes are preserved; an unverified Standard path becomes Manual review. There is no cloud fallback. Invalid setup/policy or missing/invalid model inventory remains a hard error.

`MAX_CORRECTIONS=1` enables a bounded correction using safe validation codes. It shares one second-attempt slot with `MAX_RETRIES` per phase, capped at four attempts overall and the total deadline. See [Reliability](reliability.md) for checks, conservative context limits, accounting, and known limits.

Destination checks happen before inventory/generation. Exports are staged after validated completed or degraded assessment and each complete file is published exclusively using a same-filesystem hard link; filesystems must support that operation. Ordinary publication errors roll back newly published files and clean staged files, preserving unrelated files created concurrently. This is not a crash-atomic transaction across two export files. Export errors identify when model assessment completed, so callers do not mistake a file failure for an unsuccessful model assessment. Check destinations after an interrupted export.

Step 8 adds prose checks and application-owned references addressing the saved police-report/citation issues. The original failed prose remains archived. These targeted checks cannot prove every sentence correct. The completed [repeated evaluation](../reports/test_results.md) records current failures and prose limitations. There is no evaluator or saved-output replay mode in this command.

## Verification

The offline CLI suite exercises actual CLI parsing, local inventory/client, two model stages with synthetic `httpx.MockTransport` responses, policy checks, rendering, and exports. It is separate from actual inference evidence. In the earlier step-7 integration run on 2 December 2026, the real CLI processed case 2 using Ollama `0.40.19` and `qwen3:8b`, returned Rejection review with no missing documents, and exported a High/3 assessment and matching audit. See `reports/integration/cli_verification.json` for measured timing and reviewed artifacts.

Step-8 evidence is retained separately in `reports/integration/reliability_verification.json`, covering the revised five-case smoke, targeted regression findings, and explicit degraded handling.

The final frozen v7 evaluation supersedes earlier smoke quality conclusions: case 2 degrades on all three repeats while retaining the correct Rejection review fields. This guide uses that case as a failure-aware example; the README starts with case 3. Read [current results](../reports/test_results.md) and [limitations](limitations.md); earlier successful output is not a replacement for a final repeated failure.
