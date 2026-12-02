# Motor Insurance Claim Triage Assistant

An assignment prototype supporting claim officers during initial triage. Final claim decisions remain with a human officer.

**Steps 1-9 implementation/integration are complete, using local Ollama with `qwen3:8b`.** The Streamlit interface and CLI share the triage service, targeted consistency checks, application-owned citations, bounded correction/retry, and explicit degraded results. See [UI instructions](docs/streamlit.md), [UI verification](reports/integration/ui_verification.json), [Reliability](docs/reliability.md), and [TODO.md](TODO.md). Original failures remain archived; targeted checks do not prove every statement correct. Paid OpenAI testing remains deferred. Follow [IMPLEMENTATION_PLAN.md](IMPLEMENTATION_PLAN.md) for finalized decisions.

Verification: **340 offline tests pass**, including 32 UI tests. Two real browser assessments of case 3 completed with matching JSON exports and the theft-photo remark. The separate step-8 five-case smoke yielded three completed/two degraded assessments; it is retained unchanged. Remaining extraction quality concerns and repeated evaluation are tracked explicitly.

The selected no-payment setup is documented in [Local AI setup](docs/local_ai.md). Start Ollama with `sh scripts/start_ollama.sh`, configure the local values in `.env.example`, and run `python evaluation/smoke_llm.py`. The startup script disables cloud features; the smoke runner defaults to Ollama.

## Open the Streamlit interface

With Ollama running and `.env` configured, from this project folder:

```bash
.venv/bin/python -m streamlit run streamlit_app.py
```

Open [Motor Claim Triage](http://127.0.0.1:8501). Load a synthetic case or start a new claim, edit the form/document table/history, and select **Run local triage**. The panels wrap on smaller windows. Results include all seven fields, visible degraded status where applicable, policy/evidence references, and result/input JSON downloads. Edits clear stale assessments; browsing references or downloading does not call the model again. See [the UI guide](docs/streamlit.md).

## Triage one claim from the CLI

With Ollama running and local `.env` configured, run:

```bash
.venv/bin/python -m claim_triage triage --case data/cases/case_2.json \
  --output reports/local/my_case2.result.json \
  --audit-output reports/local/my_case2.run.json
```

Add `--format json` for machine-readable stdout. The default displays the seven required headings, confidence detail, remarks, and the human decision boundary. Choose new export filenames on each run; existing files are preserved. `--output` saves the result contract, while `--audit-output` also preserves the input, full run, and local model identity. See [CLI instructions](docs/cli.md) for settings, threshold override, formats, and exit codes. The command is local-only and uses the shared service; it has no mock/replay or paid fallback mode.

A recoverable model/runtime failure produces an explicitly **degraded** deterministic result with **Low/1** confidence and exit **5**, rather than a completed AI assessment. It may still be exported. Supported specialist routing is retained; unverified Standard processing becomes Manual review. Inspect status/exit codes in automated callers.

## Local setup

Python 3.11+ is required; this workspace uses Python 3.13.9. On this Mac, `/opt/homebrew/bin/python3.13` is available; the system `python3` is 3.9 and is too old. From the project folder:

```bash
python3.13 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.lock
python -m pip install --no-deps --no-build-isolation -e .
python -m claim_triage check-setup
```

`requirements.lock` pins the application, development, and build dependencies resolved on Python 3.13/macOS Apple Silicon. For another Python 3.11+ runtime, `python -m pip install -e '.[dev]'` resolves compatible dependencies from `pyproject.toml`; regenerate the lock for that runtime before claiming identical resolution. The local `.venv` is excluded from source control and submission artifacts.

The console command `claim-triage check-setup` and `python -m claim_triage.cli check-setup` are equivalent. The setup check makes no API requests and reports whether API configuration is present; it does not verify account/model access or demonstrate a working triage pipeline.

### Configure the provider locally

```bash
cp -n .env.example .env
```

For local inference, use `LLM_PROVIDER=ollama` and `MODEL_NAME=qwen3:8b`; no key is required. `.env.example` includes the local URL, context, and timeout settings. For optional OpenAI use, explicitly select `LLM_PROVIDER=openai`, a supported model, and `OPENAI_API_KEY`. Environment variables override `.env` values; run from the project root so its `.env` is discovered. Keys are masked and omitted from diagnostics. Never submit `.env`.

```bash
claim-triage check-setup --require-api-config
```

This returns status 2 for invalid configuration or missing selected-provider settings. A successful check establishes presence only. Ollama needs a model name but no key; this command does not contact the server.

The adapter uses the official OpenAI SDK. See the [official OpenAI quickstart](https://developers.openai.com/api/docs/quickstart) and the [integration guide](docs/llm_integration.md) for current implementation and verification status.

### Configuration

| Variable | Default | Purpose |
|---|---|---|
| `LLM_PROVIDER` | `openai` in Settings; `ollama` in `.env.example` | Select local or optional remote inference |
| `OPENAI_API_KEY` | Empty | Local API credential; never logged |
| `MODEL_NAME` | Empty in Settings; `qwen3:8b` in `.env.example` | Explicit model selection |
| `OLLAMA_BASE_URL` | `http://127.0.0.1:11434` | Local-only HTTP endpoint |
| `OLLAMA_CONTEXT_LENGTH` | `16384` | Local context size |
| `OLLAMA_THINK` | `false` | Local thinking mode |
| `REPEATED_CLAIMS_THRESHOLD` | `3` | Positive integer; prior claims required for the history trigger |
| `REQUEST_TIMEOUT_SECONDS` | `20` in Settings; `120` in `.env.example` | Positive, finite per-call timeout |
| `TOTAL_TIMEOUT_SECONDS` | `60` in Settings; `300` in `.env.example` | Overall deadline, at least the per-call timeout |
| `MAX_RETRIES` | `1` | Allowed range 0-1; shares a second-attempt slot with correction per phase |
| `MAX_CORRECTIONS` | `1` | Allowed range 0-1; structured/consistency correction, four attempts overall |
| `MAX_OUTPUT_TOKENS` | `4096` | Positive output-token budget per provider call |

The accepted history rule uses a rolling **12-month** period anchored to the current claim's submission date, **excludes the current claim**, and defaults to **3 prior submitted claims**. The engine applies it before the model explains the result.

## Development checks

```bash
python -m pytest
ruff check .
ruff format --check .
python -m build --no-isolation
```

All current tests are offline and use synthetic values. Tests cover configuration precedence, invalid thresholds/timeouts, credential redaction, distinguishing configured credentials from verified API access, policy integrity/reference validation, effective threshold overrides, grounding context, and parity with the human-readable reference.

To update the lock deliberately after dependency changes:

```bash
pip-compile --extra dev --all-build-deps --allow-unsafe --strip-extras \
  --no-emit-index-url --no-emit-trusted-host \
  --output-file requirements.lock pyproject.toml
```

Use the lock for routine installation; regeneration can select newer versions within the declared bounds.

## Policy registry

```bash
claim-triage check-policy
```

This offline command validates all 21 source rules and 12 user-confirmed interpretations and displays versioned effective configuration. The canonical JSON is packaged at `src/claim_triage/resources/policy_rules.json`; [policy/policy_rules.md](policy/policy_rules.md) provides a human-readable reference with source pages, assumptions, and configuration. The registry can be loaded from another working directory or an installed wheel without requiring the original PDF.

Original policy wording remains separate from prototype interpretations. Each run can resolve a configurable history threshold without changing source/default records. Registry and effective configuration have separate SHA-256 fingerprints for traceability. `grounding_context(repeated_claims_threshold=...)` includes the full policy, interpretations, and applied threshold. Structural checks catch missing rules and invalid references; a reviewer still needs to check semantic fidelity against the assignment.

Registry validation is not claim evaluation. Document checks, date arithmetic, and routing execution are implemented separately in `claim_triage.rules`.

## Data contracts

The [contract reference](docs/data_contracts.md) defines `ClaimInput`, document evidence/subjects, scoped history, provenance, the seven-field `TriageAssessment`, and `TriageOutput` with application-owned audit metadata. Unknown inventories/history remain unknown, and synthetic completion happens only in the fixture layer. No route is selected by the schema.

```bash
claim-triage show-schema input
claim-triage show-schema assessment
claim-triage show-schema output
claim-triage validate-claim path/to/claim.json
```

These commands are offline. `validate-claim` checks a JSON file without triaging it. Machine-readable exports are in `docs/schemas/`. Pydantic validation and `validate_output_context()` additionally enforce cross-field/reference invariants; the provider's strict wire schemas are derived separately from its draft models.

## Synthetic scenarios and expectations

```bash
claim-triage check-scenarios
claim-triage validate-claim data/cases/case_1.json
```

The [scenario guide](docs/scenarios.md) explains the five fixtures in `data/cases/`, their original summaries in `data/source_cases.json`, and their human-authored targets in `evaluation/expectations.json`. Inputs contain complete labeled synthetic background while preserving each intentional gap. Expected answers are separate and are not loaded by the runtime input loader. Input hashes and a default-policy snapshot detect stale input/target pairing.

These remain human-authored targets, not model outputs. `check-scenarios` performs artifact validation only; the rules-only check below now compares actual deterministic results with those targets. Case 5's agreed default remains Manual review; its manifest also records the brief's broader Manual/Rejection-review allowance.

## Policy checks and routing

```bash
claim-triage check-rules data/cases/case_2.json --facts data/rule_facts/case_2.json
python evaluation/check_rules.py
```

The [policy-engine guide](docs/policy_checks.md) explains document checks, filing delay, calendar-month history counting, exclusions, and route precedence. The single-case command honors `REPEATED_CLAIMS_THRESHOLD`; the reproducible scenario check uses the reviewed default policy and writes `reports/rules/results.json`.

`data/rule_facts/` holds manually supplied observations for offline rule tests. The engine makes no provider calls or keyword-based narrative decisions. Without reviewed observations, it requests narrative interpretation before allowing Standard processing. These results remain explicitly marked `ai_generated: false`; actual local AI outputs are saved separately below.

## LLM integration

```bash
# Actual local inference; start Ollama first:
python evaluation/smoke_llm.py
```

The [integration guide](docs/llm_integration.md) documents `await triage_claim(claim, settings)`, packaged prompts, structured drafts, policy decisions, confidence/citation checks, and bounded requests. The smoke helper saves completed or explicitly degraded runs uniquely under `reports/runs/`. The implemented `triage` CLI supports explicit result/audit exports; failures never create a completed AI result. The [reliability guide](docs/reliability.md) covers targeted checks, correction limits, conservative context handling, provenance, and unknown usage accounting.

The previous OpenAI generation attempt received `credit_balance_exhausted`; paid testing remains deferred. The selected local integration and its verification status are documented in `docs/local_ai.md` and `reports/integration/verification.json`. Offline tests use mocked HTTP and remain separate from measured local-model outputs.

## Directory layout

- `src/claim_triage/`: configuration, contracts, policy engine, providers, shared LLM service, triage CLI, and offline diagnostics.
- `tests/`: offline tests.
- `src/claim_triage/resources/`: canonical, packaged policy JSON and runtime prompts.
- `policy/`: human-readable policy reference; `prompts/README.md`: links to actual packaged templates in `src/claim_triage/resources/prompts/`.
- `data/cases/`: five validated synthetic inputs; `data/source_cases.json`: original input summaries; `data/edge_cases/`: future extra tests.
- `data/rule_facts/`: manual observations for deterministic tests, separate from runtime claim inputs and expected assessments.
- `evaluation/expectations.json`: human-authored targets; `evaluation/check_rules.py`: reproducible rules-only comparisons.
- `reports/rules/results.json`: deterministic evidence; `reports/integration/verification.json`: integration status; `reports/integration/local_smoke_review.json`: actual local checks and assistant review. `reports/runs/`: uniquely saved local model outputs.
- `docs/`: contracts, schemas, scenarios, policy checks, and LLM integration; solution design and limitations are future artifacts.

The full submission will include runnable code, prompts, all five scenario evaluations, a README, an eight-page design PDF, and limitations. These future deliverables are tracked separately rather than represented as completed features.
