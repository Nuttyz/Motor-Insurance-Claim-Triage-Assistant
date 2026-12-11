# Motor Insurance Claim Triage Assistant

A Python prototype that helps a claim officer summarize a motor claim, check the supplied policy and documents, identify risk indicators, and choose an initial review route. A human officer retains every final coverage, approval, rejection, payment and communication decision.

## Table of contents

- [What runs](#what-runs)
- [Project structure](#project-structure) and [reading paths](#reading-paths)
- [Hardware requirements for reviewers](#hardware-requirements-for-reviewers)
- [Install and configure](#install-and-configure)
- [Start local inference](#start-local-inference)
  - [CLI](#cli)
  - [Streamlit](#streamlit)
- [Verify without inference](#verify-without-inference)
- [Recorded results](#recorded-results)
- [Assumptions and limitations](#assumptions-and-limitations)
- [Configuration and technical references](#configuration-and-technical-references)
- [Repository contents](#repository-contents)

## What runs

The local CLI and Streamlit interface share one service:

1. Ollama `qwen3:8b` extracts evidence-linked facts from the narrative and document descriptions.
2. Python checks the policy, applicable document requirements, filing dates, claim history and routing precedence using structured input and accepted facts.
3. The local model explains the checked result and assesses confidence. The application validates it and attaches references. Bounded failures produce an explicit deterministic degraded result.

The seven required fields are **Claim Summary**, **Initial Coverage Assessment**, **Missing Information**, **Risk Flags**, **Recommended Routing**, **Reasoning**, and **Confidence Level**. Confidence also has a score/rationale; remarks record the theft-photo exception. The routes are Standard processing, Manual review, Fraud review and Rejection review. Review routes are recommendations, not final claim actions.

Both interfaces run locally without an API key. Python owns the policy decisions. A claim officer reviews disputed accounts and document adequacy.

## Project structure

```text
streamlit_app.py               Streamlit entry point
src/claim_triage/
  cli.py, triage_cli.py        CLI commands, single-claim assessment and exports
  ui.py                        Claim form and officer-facing results
  service.py                   Coordinates interpretation, policy checks and explanation
  rules.py                     Applies coverage, document, risk and routing rules
  reliability.py               Checks generated explanations and defines fallback policy
  ollama_provider.py           Sends structured requests to the local model
  resources/
    policy_rules.json          Policy registry loaded at runtime
    prompts/                   Versioned interpretation and explanation templates
prompts/README.md              Explains the active v8 templates and prompt design
data/
  cases/                       Five supplied claim scenarios in runnable JSON
  edge_cases/                  Standard-processing, boundary and challenge inputs
evaluation/                    Expected outcomes, evaluation runners and report builder
tests/                         Offline software tests and synthetic provider responses
reports/
  evaluation/                  Saved model inputs, outputs, checks and v8 case review
  test_results.md              December 2 benchmark and retrospective assessment
docs/                          Operating guides, assumptions and limitations
deliverables/                  Local design files shared separately by email (not in Git)
scripts/                       Ollama startup and submission packaging
pyproject.toml                 Dependencies, entry points and build settings
requirements.lock              Pinned dependencies for the verified environment
.env.example                   Key-free local configuration
```

### Reading paths

- **Understand one claim end to end.** See abbreviated Case 3 JSON for `claim`, accepted `facts`, Python policy `result`, and the final output, with a plain-language explanation of `_triage`. [Worked walkthrough](docs/triage_walkthrough.md) · [Core code reading guide](docs/core_code_guide.md)
- **Review the five cases without installing anything.** Each assessment links to its saved input and actual output. Start with case 4 to see how a correct route can still omit a material risk flag. [V8 case assessments](reports/evaluation/v8_core_review_2026-12-09.md)
- **Trace one claim through the code.** Start with the theft input. Follow the service into the policy rules to see why the police report is required and damage photos are waived, then follow the explanation checks. [Input](data/cases/case_3.json) · [Service](src/claim_triage/service.py) · [Rules](src/claim_triage/rules.py) · [Explanation checks](src/claim_triage/reliability.py)
- **Understand what was tested.** The offline tests exercise software behavior with synthetic responses. The model evaluation scores saved assessments on policy fields, extraction and completion. Compare a rule test with the scoring function and the recorded outcomes. [Rule tests](tests/test_rules.py) · [Evaluation scoring](evaluation/suite.py) · [Recorded results](#recorded-results)

## Hardware requirements for reviewers

| What you want to do | What you need |
|---|---|
| Read the saved results | Unzip the submission and open the [five case assessments](reports/evaluation/v8_core_review_2026-12-09.md) in a Markdown viewer or text editor. No installation or GPU is required. |
| Run the offline tests | Install Python, the project and the development dependencies, and copy the example configuration as shown below. Run `.venv/bin/python -m pytest -q` from the project root. The suite runs on CPU with simulated model responses and requires no Ollama server or model download. |
| Run live triage in the CLI or Streamlit | Install the Python environment and run Ollama on the same machine. Allow about **5.2 GB of disk space for the model alone**, plus space for Ollama and Python. Available memory must accommodate the loaded model, its configured 16,384-token context and working buffers. A minimum RAM or VRAM capacity has yet to be measured. |

**Tested setup.** The December 9 evaluation ran on an Apple M4 Pro with macOS, Python 3.13.9, Ollama 0.40.19 and `qwen3:8b`. Across 18 assessments, median pipeline time was 13.1 seconds per claim. Setup, initial model download and UI rendering fall outside that timing. [Evaluation results](reports/evaluation/v8_core_review_2026-12-09.md)

To check live inference on another machine, follow the [CLI theft example](#cli) after setup.

## Install and configure

Run commands from the project root. The project declares Python 3.11 or newer. The lock file reproduces the dependencies tested on macOS Apple Silicon with Python 3.13.9.

Install Python 3.13 for the commands below. Live triage also requires a separate [Ollama installation](https://ollama.com/download/mac). The initial package and model downloads require internet access. After setup, inference runs locally.

```bash
python3.13 -m venv .venv
.venv/bin/python -m pip install -r requirements.lock
.venv/bin/python -m pip install --no-deps --no-build-isolation -e .
if [ ! -e .env ]; then
  cp .env.example .env
fi
.venv/bin/python -m claim_triage check-setup --require-api-config
```

The example selects local Ollama and `qwen3:8b`. Keep `.env` private. Environment variables override its values. The setup check validates configuration offline. The CLI example below verifies model access.

## Start local inference

In terminal A, start the cloud-disabled loopback server and leave it running:

```bash
sh scripts/start_ollama.sh
```

In terminal B, download the model once and inspect inventory:

```bash
ollama pull qwen3:8b
ollama list
```

If `ollama` is not in PATH on macOS, use `/Applications/Ollama.app/Contents/Resources/ollama` instead. The startup script supports that path. If port 11434 is occupied by the GUI server, quit that instance before starting the script; a GUI launch does not inherit the script's environment. See [installation, stop/restart and troubleshooting](docs/local_ai.md).

### CLI

With Ollama running, assess the theft case:

```bash
.venv/bin/python -m claim_triage triage --case data/cases/case_3.json --format json
```

A completed run exits with code **0** and reports `metadata.processing_status` as `completed`. Expect **Manual review**, “Provide police report.” as the only missing item, and a remark waiving damage photos. A deterministic fallback can produce the same referral. It exits with code **5**, reports `degraded`, and includes a fallback reason.

To save the result and its audit record, add `--output` and `--audit-output` with fresh filenames. [CLI options and exit codes](docs/cli.md)

### Streamlit

In another terminal, with Ollama running:

```bash
.venv/bin/python -m streamlit run streamlit_app.py
```

Open [the interface](http://127.0.0.1:8501), select a synthetic case and **Load selected claim**, then **Validate input** or **Run local triage**. Review status, seven fields, remarks and references. Download result and assessed-input JSON if needed; edits clear stale results. The application inspects document metadata/descriptions, not uploaded images/PDFs. Stop Streamlit with Ctrl+C in its terminal; stop the script-started Ollama with Ctrl+C in terminal A. Model weights stay downloaded. See [UI instructions](docs/streamlit.md).

## Verify without inference

After installation, run these commands from the project root. All three work without Ollama.

| Command | What it checks |
|---|---|
| `.venv/bin/python -m pytest -q` | Runs the software suite. All 383 tests passed from the extracted December 10 ZIP. |
| `.venv/bin/python evaluation/run_evaluation.py --suite all` | Validates the catalog of 29 unique synthetic inputs. |
| `.venv/bin/python evaluation/build_results_report.py --check` | Rebuilds the historical report in memory and compares it with the saved Markdown and JSON. |

For a new live model run, see the [evaluation guide](docs/evaluation.md).

## Recorded results

On December 9, local `qwen3:8b` completed **18/18** v8 assessments: three repeats of each supplied case and three of the Standard-processing case.

| V8 result | Five supplied cases | Including Standard |
|---|---:|---:|
| Completed | 15/15 | 18/18 |
| All expected policy fields matched | 12/15 | 15/18 |
| Exact narrative extraction | 9/15 | 12/18 |
| Passed all three checks | 9/15 | 12/18 |

All repeats selected the expected route. Case 1 missed third-party involvement in the narrative, although structured input preserved both document requests. Case 4 missed explicit severe damage and its independent risk flag on every repeat. Four prior claims still triggered Fraud review. Case 2 completed all three racing-exclusion explanations after three fallbacks in the December 2 batch. These are results on known synthetic cases. [V8 outputs and assessments](reports/evaluation/v8_core_review_2026-12-09.md) · [Historical benchmark](reports/test_results.md)

## Assumptions and limitations

The [assumptions register](docs/assumptions.md) separates the assignment's source rules from all 12 user-confirmed interpretations. In particular: check every applicable requirement; police reports satisfy incident reports; theft photos may be skipped with a remark while police reports remain required; third-party contact and vehicle evidence are separate; unknown late reasons remain unknown and require inquiry; the history trigger is **3 prior claims in 12 calendar months excluding the current claim**, configurable; an officer makes final decisions. Synthetic fixture background is labeled and is not invented for new runtime claims.

Officers assess narrative inconsistencies and verify the underlying evidence. The prototype checks document metadata and concrete input discrepancies. Its wording checks can accept overly definite explanations, including provisional flood coverage in case 5. Confidence labels are advisory. [Limitations and proposed improvements](docs/limitations.md)

## Configuration and technical references

| Setting | Supplied local value / behavior |
|---|---|
| `LLM_PROVIDER`, `MODEL_NAME` | `ollama`, `qwen3:8b`; explicit selection required |
| `OLLAMA_BASE_URL` | `http://127.0.0.1:11434`; loopback HTTP only |
| `OLLAMA_CONTEXT_LENGTH`, `OLLAMA_THINK` | `16384`, `false` |
| `REPEATED_CLAIMS_THRESHOLD` | `3`; positive integer; CLI/UI per-run override |
| `REQUEST_TIMEOUT_SECONDS`, `TOTAL_TIMEOUT_SECONDS` | `120`, `300`; finite positive, total at least per-call |
| `MAX_RETRIES`, `MAX_CORRECTIONS` | Each 0–1; share one second-attempt slot per phase, at most four total attempts |
| `MAX_OUTPUT_TOKENS` | `4096` per call |
| `OPENAI_API_KEY` | Blank and unused by local provider; not required |

Use the supplied `.env.example` to select local inference. A CLI threshold override takes precedence over environment variables and `.env`. The UI threshold applies to the current assessment.

[Reviewer guide](docs/submission_guide.md) · [Prompt design](prompts/README.md) · [Policy reference](policy/policy_rules.md) · [Data contracts](docs/data_contracts.md) · [Reliability checks](docs/reliability.md)

## Repository contents

The repository includes the prototype, tests, versioned prompts and saved evaluation evidence. The Word design document, evaluation appendix and PowerPoint presentation are shared separately by email. Start with the [reviewer guide](START_HERE.md), then follow [installation](#install-and-configure) from your local checkout.

The current Word design document has eight pages, with detailed case review and the rubric in a separate appendix. The [earlier eight-page design PDF](docs/solution_design.pdf) remains in the repository as historical context.
