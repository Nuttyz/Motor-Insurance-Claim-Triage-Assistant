# Reviewer and submission guide

## December 9 review package

Start with the [five v8 assessments and Standard-processing comparison](../reports/evaluation/v8_core_review_2026-12-09.md). Review the actual outputs beside the inputs, especially the missing case-4 risk flag. The [limitations summary](limitations.md) distinguishes confirmed findings from questions for a broader evaluation. The adjacent release checksum and verification record identify the packaged bytes and checks performed on the extracted copy.

The [v4 design document](../deliverables/motor_insurance_claim_triage_solution_design_updated_v4.docx), [presentation](../deliverables/motor_insurance_claim_triage_solution_design_updated_v4.pptx) and [PDF](../deliverables/motor_insurance_claim_triage_solution_design_updated_v4.pdf) are the design deliverables in this package. The records below retain the earlier submission history.

## Find the evidence

| Item | Location and status |
|---|---|
| Setup, run commands, dependencies, model/configuration, results summary | [README](../README.md) |
| Runnable prototype | [Streamlit entry point](../streamlit_app.py), [CLI entry point](../src/claim_triage/cli.py), shared [service](../src/claim_triage/service.py) |
| Canonical policy and assumptions | [Versioned registry](../src/claim_triage/resources/policy_rules.json), [source-policy reference](../policy/policy_rules.md), [assumptions register](assumptions.md) |
| Actual runtime prompt templates | [Prompt index](../prompts/README.md), [interpretation v8](../src/claim_triage/resources/prompts/interpret_ollama_v8.md), [explanation v8](../src/claim_triage/resources/prompts/explain_v8.md) |
| Input/output contracts | [Contract reference](data_contracts.md), [input schema](schemas/input.schema.json), [output schema](schemas/output.schema.json) |
| Five supplied scenarios, original summaries and separate targets | [Scenario guide](scenarios.md), [inputs](../data/cases/case_1.json), [original summaries](../data/source_cases.json), [expectations](../evaluation/expectations.json) |
| Actual inputs/outputs and candidate assessments | [Results report](../reports/test_results.md), [unabridged representative snapshots/measurements](../reports/test_results.json) |
| Primary repeated local-model evidence | [Final frozen batch](../reports/evaluation/final_20261202T073043Z_1aaf1db2/report.json), [baseline comparison](../reports/evaluation/comparison.json), [prose review](../reports/evaluation/prose_review.json) |
| Simulated provider faults, separately labeled | [60 simulated checks](../reports/evaluation/faults_aa3479ae.json); no HTTP/inference, not model-accuracy evidence |
| Final-source connector failures | [Four checks](../reports/evaluation/current_controlled_failures.json); zero generation, explicit fallback |
| Local UI/CLI integration evidence | [UI verification](../reports/integration/ui_verification.json), [earlier CLI verification](../reports/integration/cli_verification.json); historical versions, not replacements for final repeated results |
| Limitations, risks and next improvements | [Limitations](limitations.md) |
| Dependency and build definitions | [Pinned lock](../requirements.lock), [project metadata](../pyproject.toml), [key-free configuration example](../.env.example) |
| Milestone status | [TODO](../TODO.md) |
| Solution design PDF/editable source | [Eight-page PDF](solution_design.pdf), [editable content](solution_design.md), [builder/authoring notes](solution_design_authoring.md); all pages visually inspected |
| December 2 archive and clean-install review | `motor_claim_triage_submission_2026-12-02.zip`, separate `SHA256SUMS`, [clean verification](../reports/submission/verification.json) and [requirement review](../reports/submission/requirements_review.md) |

## December 2 review sequence

1. Read the eight-page design, README summary, assumptions and limitations. The selected path is local Ollama `qwen3:8b`, with human final decisions and no payment/API key required.
2. Read the saved results before running anything. Each supplied scenario and the complete Standard path show unchanged actual repeat-1 output, every repeat link and a written assessment. Case 2 is explicitly degraded; it is not replaced by an earlier successful smoke.
3. Install using the README's Python 3.13 lock path. Configure `.env` locally, start Ollama with `sh scripts/start_ollama.sh`, and pull `qwen3:8b` once. The runtime and approximately 5.2 GB model weights are separate downloads.
4. Perform the offline checks below. They establish configuration/contracts/artifact consistency and software behavior, without demonstrating new inference.
5. Optionally run the live CLI example or open Streamlit. In the UI, load case 3, validate, run local triage, inspect the waived-photo remark and police-report gap, then download input/result. Run details identify completed versus degraded state and the current model. Fresh inference may vary from archived text.
6. For the full new repeated evaluation, use the explicit opt-in command in the evaluation guide. It consumes local resources and creates a new batch; the saved results can be reviewed without rerunning it.

From the project root after installing dependencies, the offline review path is:

```bash
.venv/bin/python -m claim_triage check-setup --require-api-config
.venv/bin/python -m claim_triage check-policy
.venv/bin/python -m claim_triage check-scenarios
.venv/bin/python -m claim_triage validate-claim data/cases/case_3.json
.venv/bin/python evaluation/run_evaluation.py --suite all
.venv/bin/python evaluation/build_results_report.py --check
.venv/bin/python -m pytest -q
```

The catalog reports 29 unique valid inputs and zero requests; the actual frozen batch comprises 41 workflows. `--check` validates saved report content and frozen evidence hashes, not current Ollama availability. Source/prompt changes should yield a new evaluated batch and report, not retroactively altered historical outputs.

For one optional fresh local run:

```bash
.venv/bin/python -m claim_triage triage --case data/cases/case_3.json --format json
```

Exit 0 is a completed model result; exit 5 is a valid explicitly degraded deterministic result with Low/1 confidence. Other exits indicate input/configuration (2), hard runtime (3), export (4) or interrupt (130). Inspect `metadata.processing_status`; a JSON response with the correct route can still be degraded or contain prose defects. See [CLI](cli.md), [UI](streamlit.md), [local runtime](local_ai.md) and [evaluation](evaluation.md) for detailed controls.

## Interpret the findings

The final batch has 41/41 matching policy fields, 33/41 exact extractions, 35 completed/6 degraded outputs and 27/41 combined targeted passes. Combined pass is not a general truth judgment. Known accepted-prose issues include invented uncertainty, references to empty remarks, and Standard wording implying document verification is unnecessary. Independent human officer review was not performed. All final outputs retain `human_review_required=true`.

Median pipeline latency is 15.907 seconds and p95 is 20.325 seconds; inventory/export/UI time is excluded. Reported local usage is 281,207 tokens including rejected responses, across 100 generation attempts. API fees for those local workflows are USD 0; energy, hardware, labor, total operating cost and business savings were not measured. Synthetic fault counts and historical runs are not combined with those measurements.

## December 2 reproduction and packaging boundaries

The verified workspace uses Python 3.13.9 on macOS arm64, Streamlit 1.67.0 and Ollama 0.40.19. The final model digest is `500a1f067a9f782620b40bee6f7b0c89e17ae61f686b92c24933e4ca4b2b8b41` (`Q4_K_M`). Model tags can change on a later pull. New runs record installed identity; do not silently claim a changed model reproduces the frozen benchmark. The full configuration and hashes are in the recorded batch.

Step 11 verified report reproduction from an extracted source distribution and archive secret exclusions. Step 12 checked documentation commands against the existing locked environment and an unpacked source tree; it did not perform an empty-environment install. Step 14 now verifies a fresh Python 3.13.9/macOS arm64 environment with all 62 pinned dependencies downloaded independently and extracted source installed without system-site packages. All 368 tests pass there, along with 16 offline commands, dependency/lint/format/report checks and installed-wheel resource/fallback checks.

[Step-12 verification](../reports/documentation/verification.json) retains its historical 17 working-environment commands and six unpacked-source checks. The full suite was rerun in step 14. Documentation-only checks and mocked tests do not add model-accuracy observations.

That verification retains its historical documentation hashes. [Step-13 verification](../reports/design/verification.json) records the newer design/documentation snapshot: eight A4 pages, embedded fonts, actual example/result checks, deterministic rebuild, rendered bounds and visual inspection of every page. [The contact sheet](../reports/design/contact_sheet.jpg) summarizes the rendered pages. Editing a later status link does not retroactively change what step 12 verified.

[Final verification](../reports/submission/verification.json) adds a new actual case-3 CLI run from the clean environment: completed exit 0, two local requests, 21.686 seconds and 5,595 reported tokens, with the police report as the only gap and the waiver remark retained. This remains separate from the frozen 41-workflow benchmark. A temporary loopback Streamlit server became healthy and was stopped; existing services were left alone. No paid provider was called. The design's page-8 roadmap remains its original step-13 snapshot; this final record documents completion of its submission checks.

Use the complete source deliverable for evaluation/docs/report reproduction. A runtime wheel contains the package/resources and five inputs, but omits the source-level report/evaluation scripts and design. The source distribution includes the design PDF, editable content and builder; PDF-authoring libraries are optional, separate dependencies. Model weights, `.venv`, `.env`, local credentials and unrelated files must stay outside the submission. Logs/audits are claim data even though this project's evidence is synthetic. The bundled policy registry is usable without the original assignment PDF; submit the design as the discoverable design deliverable alongside the source package.

The final ZIP additionally places an identical design PDF at the root and contains a self-excluding per-file manifest. Use `python scripts/package_submission.py --verify /absolute/path/to/archive.zip` and the separately supplied ZIP checksum. All manifest entries, CRCs, required artifacts, private-path exclusions and known credential checks were inspected; deliberate tampering is detected. Historical QA hashes are not rebased to later documentation edits. The archive manifest identifies final delivered bytes; hashes are integrity checks, not signatures.
