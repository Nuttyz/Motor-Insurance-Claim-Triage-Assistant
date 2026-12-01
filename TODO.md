# Implementation checklist

Updated: 1 December 2026. Target package-ready date: 10 December; deadline: 11 December 2026.

Status: step 1 complete; step 2 (policy registry) is next. Checkboxes indicate completed milestones, not scheduled work. This checklist is updated as each milestone finishes.

- [x] Planning: review the assignment and finalize policy, document, routing, fixture, confidence, and configurable history-threshold decisions.
- [x] **1. Project setup:** Python environment, installable package, dependencies/lock, validated configuration, setup diagnostics, secret exclusions, and verification checks. Local setup verified; live API access remains the external prerequisite below.
- [ ] **2. Policy registry:** preserve source rules separately from agreed prototype interpretations and configuration.
- [ ] **3. Data contracts:** validated claim input and seven-field output, confidence labels/scores, remarks, and audit metadata.
- [ ] **4. Synthetic fixtures:** complete the five scenarios, preserve intended gaps, record provenance, and define expectations.
- [ ] **5. Policy checks:** documents, report equivalence, theft-photo exception, dates, coverage, risk, configurable history trigger, and routing precedence.
- [ ] **6. LLM integration:** actual provider adapter, structured interpretation/explanation, full policy grounding, and confidence rationale.
- [ ] **7. End-to-end CLI:** genuine model-assisted single-case result and export.
- [ ] **8. Reliability:** consistency checks, bounded retries, failure/degraded states, injection defenses, and versioned audit records.
- [ ] **9. Streamlit interface:** case selection, editable input, results, policy references, review boundary, and JSON export.
- [ ] **10. Evaluation:** five scenarios, repeated runs, standard path, boundaries, configuration overrides, and failures; fix material issues.
- [ ] **11. Results report:** actual inputs/outputs, assessments, limitations, latency, usage, and available cost measurements.
- [ ] **12. Submission documentation:** verified run instructions, model/configuration details, assumptions, limitations, and improvements.
- [ ] **13. Solution design:** eight-page document, diagrams, real evaluation findings, PDF export, and visual inspection.
- [ ] **14. Verify and package:** clean installation, requirement review, archive/secret inspection, and submission-ready files.

## Step 1 details

- [x] Inspect the workspace and finalized plan; preserve existing files.
- [x] Identify a compatible local interpreter: Python 3.13.9.
- [x] Install project and development dependencies in `.venv`.
- [x] Save pinned dependency resolution in `requirements.lock`; verify all 62 pinned entries match installed versions.
- [x] Validate configuration and setup CLI; run offline tests, lint, and packaging checks.
- [x] Check credential/model availability without exposing values: neither `OPENAI_API_KEY` nor `MODEL_NAME` is configured in the current environment; no local `.env` exists.

## External prerequisite for live integration

Configure `OPENAI_API_KEY` and `MODEL_NAME` locally in `.env` before live provider checks. Actual account/model access is **unverified**. This does not prevent policy, schema, fixture, and offline test development. Do not put API keys in this checklist, reports, or chat.

## Verification log

Completed on 1 December 2026 using Python 3.13.9 on macOS Apple Silicon:

| Check | Result |
|---|---|
| `python -m pytest -q` | 12 passed; offline configuration, precedence, timeout, threshold, and secret-redaction tests |
| `ruff check .` | Passed |
| `ruff format --check .` | Passed |
| `python -m pip check` | No broken requirements |
| Installed versions versus `requirements.lock` | All 62 pinned entries match |
| `python -m build --no-isolation` | Source archive and wheel built successfully |
| Archive/ignore inspection | Source includes lock and `.env.example`; archives exclude `.env`/`.venv`; local secret/environment ignore rules verified |
| `claim-triage check-setup` | Valid local setup; default threshold 3, window 12 months, current claim excluded |
| Live model access | Unverified: key/model not configured; zero API requests |

No claim assessment has been performed. A source/wheel build is packaging verification, not the later clean-environment reproduction milestone or evidence of a working triage pipeline.
