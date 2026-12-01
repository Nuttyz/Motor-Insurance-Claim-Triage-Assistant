# Motor Insurance Claim Triage Assistant

An assignment prototype supporting claim officers during initial triage. Final claim decisions remain with a human officer.

**Current milestone: project setup.** Configuration and offline setup diagnostics are implemented. Claim triage, the UI, policy execution, and live evaluation are subsequent milestones. Follow [TODO.md](TODO.md) for progress and [IMPLEMENTATION_PLAN.md](IMPLEMENTATION_PLAN.md) for the finalized design decisions.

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

All current tests are offline and use synthetic values. Tests cover configuration precedence, invalid thresholds/timeouts, credential redaction, and distinguishing configured credentials from verified API access.

To update the lock deliberately after dependency changes:

```bash
pip-compile --extra dev --all-build-deps --allow-unsafe --strip-extras \
  --no-emit-index-url --no-emit-trusted-host \
  --output-file requirements.lock pyproject.toml
```

Use the lock for routine installation; regeneration can select newer versions within the declared bounds.

## Directory layout

- `src/claim_triage/`: Python package, configuration, and setup CLI.
- `tests/`: offline tests.
- `policy/`, `prompts/`: future versioned rules and actual LLM prompts.
- `data/cases/`, `data/edge_cases/`: future synthetic fixtures.
- `evaluation/`, `reports/runs/`: future evaluator and saved synthetic live results.
- `docs/`: future solution design and limitations.

The full submission will include runnable code, prompts, all five scenario evaluations, a README, an eight-page design PDF, and limitations. These future deliverables are tracked separately rather than represented as completed features.
