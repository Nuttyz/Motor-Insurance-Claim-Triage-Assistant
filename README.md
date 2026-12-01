# Motor Insurance Claim Triage Assistant

An assignment prototype supporting claim officers during initial triage. Final claim decisions remain with a human officer.

**Completed milestones: steps 1-5, including deterministic policy checks and routing.** All five scenarios match their route/finding targets using explicitly manual narrative observations. LLM interpretation/explanation, full AI triage, UI, and live evaluation remain later milestones. Follow [TODO.md](TODO.md) for progress and [IMPLEMENTATION_PLAN.md](IMPLEMENTATION_PLAN.md) for finalized decisions.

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
cp .env.example .env
```

Edit `.env` locally to set `OPENAI_API_KEY` and `MODEL_NAME`. Use a model available to your account that supports structured outputs. No model is selected implicitly. Environment variables override `.env` values; run from the project root so its `.env` is discovered. Keys are masked in settings representations and omitted from diagnostic output. Never commit the `.env` file or include it in a submission archive.

```bash
claim-triage check-setup --require-api-config
```

This returns status 2 for invalid configuration or missing required API settings. A successful configuration check establishes presence only; actual provider/model access will be tested when the LLM integration is implemented. No credentials or model are currently assumed to be available.

The initial adapter will use the official OpenAI SDK, which supports environment-based API keys. See the [official OpenAI quickstart](https://developers.openai.com/api/docs/quickstart). Model requests are not implemented in this milestone.

### Configuration

| Variable | Default | Purpose |
|---|---|---|
| `LLM_PROVIDER` | `openai` | Planned provider adapter |
| `OPENAI_API_KEY` | Empty | Local API credential; never logged |
| `MODEL_NAME` | Empty | Explicit model selection |
| `REPEATED_CLAIMS_THRESHOLD` | `3` | Positive integer; prior claims required for the history trigger |
| `REQUEST_TIMEOUT_SECONDS` | `20` | Positive, finite per-call timeout |
| `TOTAL_TIMEOUT_SECONDS` | `60` | Positive, finite overall deadline, at least the per-call timeout |
| `MAX_RETRIES` | `1` | Allowed range 0-1, per phase |

The accepted history rule uses a rolling **12-month** period anchored to the current claim's submission date, **excludes the current claim**, and defaults to **3 prior submitted claims**. This milestone validates configuration; policy computation arrives in the rule-engine milestone.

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

These commands are offline. `validate-claim` checks a JSON file without triaging it. Machine-readable exports are in `docs/schemas/`. Pydantic validation and `validate_output_context()` additionally enforce cross-field and reference invariants that plain JSON Schema does not capture; provider-specific schema adaptation is deferred to LLM integration.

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

`data/rule_facts/` holds manually supplied, evidence-linked observations for offline rule tests. The engine makes no provider calls or keyword-based narrative decisions. Without reviewed observations, it requests narrative interpretation before allowing Standard processing. These results are explicitly marked `ai_generated: false`; genuine model-assisted triage remains a later milestone.

## Directory layout

- `src/claim_triage/`: Python package, configuration, and setup CLI.
- `tests/`: offline tests.
- `src/claim_triage/resources/`: canonical, packaged policy JSON.
- `policy/`: human-readable policy reference; `prompts/`: future actual LLM prompts.
- `data/cases/`: five validated synthetic inputs; `data/source_cases.json`: original input summaries; `data/edge_cases/`: future extra tests.
- `data/rule_facts/`: manual observations for deterministic tests, separate from runtime claim inputs and expected assessments.
- `evaluation/expectations.json`: human-authored targets; `evaluation/check_rules.py`: reproducible rules-only comparisons.
- `reports/rules/results.json`: actual deterministic check evidence; the live evaluator/results in `reports/runs/` remain future work.
- `docs/`: data-contract reference and JSON Schema exports; solution design and limitations are future artifacts.

The full submission will include runnable code, prompts, all five scenario evaluations, a README, an eight-page design PDF, and limitations. These future deliverables are tracked separately rather than represented as completed features.
