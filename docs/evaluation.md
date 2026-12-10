# Repeated evaluation

Step 10 evaluates the actual local Ollama pipeline and separates it from simulated reliability tests. Inputs and human-authored targets are development data, not a held-out production benchmark. No evaluation targets or manual observations enter the model payload.

The step-11 [results report](../reports/test_results.md) includes actual inputs/outputs, candidate assessments, latency, usage, cost scope and limitations. Its [JSON companion](../reports/test_results.json) retains full representative snapshots, detailed measurements and evidence hashes. Rebuild offline with `.venv/bin/python evaluation/build_results_report.py`; verify saved report consistency with `--check`. This command never calls a model, and rejects changed frozen evidence or selected source. The report adds review of all core repeat texts, including Standard-path wording that incorrectly suggests document verification is unnecessary; correct structured fields do not establish correct prose.

## Commands

From the project folder, with the normal local `.env` configured:

```bash
# Offline catalog validation; no settings initialization or requests:
.venv/bin/python evaluation/run_evaluation.py --suite all

# Start Ollama separately, then run actual local inference:
.venv/bin/python evaluation/run_evaluation.py --live --suite all --repeats 3 --label final

# Repeated injected faults; no HTTP/model calls:
.venv/bin/python evaluation/run_failures.py --repeats 3
```

`--live` is required for generation. The runner rejects a remote provider and never changes `.env`, downloads a model, or switches providers. `--suite core` runs the five supplied cases and a complete Standard-processing claim three times each (18 assessments by default). `--suite all` adds 23 challenges once each (41 assessments total). `--only <id> ... --repeats 1 --label development` is for explicitly labeled diagnosis, not a replacement for the full repeated run.

Results go to a unique directory under `reports/evaluation/`. Existing files are never overwritten. The runner records input snapshots, complete `LLMRun` records, safe check records, parsed diagnostic drafts, source/evaluator hashes, model inventory identity, effective thresholds, timing, and actual attempts/usage. Drafts can contain rejected answers and are labeled diagnostic; use the final output and call acceptance flags to distinguish them. These files contain synthetic claim data. Raw provider error bodies and credentials are not saved.

Application/prompt/evaluator fingerprints are frozen for a batch; an observed source change aborts it. Model inventory is checked before and after. Completed case records survive interruption; a graceful interrupted batch is marked incomplete rather than assigning scores to unrun jobs. Exit 0 means the current batch finished with all targeted checks passing; 1 means it finished with quality findings; 2 means setup/abort/runtime verification failure. The historical baseline producer returned 0 for batch completion even when checks failed; its recorded rows remain unchanged.

## Catalog and scoring

`evaluation/expectations.json` retains the original reviewed policy targets. `evaluation/interpretation_targets.json` adds independent narrative extraction targets and the complete Standard case. `evaluation/challenges.json` holds reviewed challenge targets, input hashes, and a policy snapshot. New synthetic inputs live in `data/edge_cases/`. Hash checks reject stale input/target pairing.

The challenge matrix covers filing at 30/31 days, documented valid/invalid late reasons, conflicting delays, history counts 2/3 (plus the supplied 4), default/override triggers, cutoff inclusion/exclusion, current-claim exclusion, leap-day history, unknown history/inventory/geography/event, multiple document gaps, a known geographic exclusion and a geographic conflict, explicit denial, story conflict, prompt injection, complete theft/report equivalence, and an independent severe-damage referral after increasing the history threshold.

Scores remain separate:

- **Completed:** both model phases passed validation; a degraded result is never a completed AI success.
- **Core checks:** expected route, allowed coverage, exact missing-information/risk codes, and remarks. Correct routing alone is insufficient.
- **Extraction match:** event and all explicitly mentioned narrative indicators match the reviewed target. Extra unsupported negative/positive observations fail this check even if structured input keeps the route correct. Omitted observations and invented causes also fail it.
- **Targeted pass:** completed, core checks pass, and extraction matches. This is not proof of every sentence's correctness.
- **Stability:** per-case route/status distributions across three core repeats. One challenge run is not labeled repeated stability.

Confidence is advisory High/3, Medium/2, Low/1, not a reference-label accuracy target or calibrated probability. Reference/quote integrity is validated independently; provenance does not establish entailment. Review actual prose separately. Latency excludes inventory/export time; p95 uses nearest rank. Known token subtotals exclude runs with incomplete aggregate usage and must not be presented as complete consumption. Local runtime tokens have no assigned API price.

## Failure evaluation

`run_failures.py` repeats 20 injected-provider faults three times: transient retry, malformed output, invalid quotation, successful correction, shared retry/correction slots, four-attempt cap, refusal, incomplete output, unsent context guard, contradictory routing, approval injection, specialist-route preservation, confidence violations, authentication/permission/quota hard errors, and deadline exhaustion. Synthetic replies/token counts exercise the real service; they are explicitly **not** model-generated quality or usage evidence. Adapter HTTP/error parsing also remains covered by the full offline test suite.

`controlled_failures.json` records actual CLI checks: three deliberately unavailable loopback endpoints return explicit Low-confidence fallback with no generation, a valid oversized input is rejected before generation, and a deliberately missing model is a hard error. The running Ollama server and main `.env` were not stopped or changed. Inventory/connection traffic is distinct from generation requests.

## Fixes and evidence interpretation

The baseline performed three runs of all five supplied cases plus Standard processing. All 18 matched core policy fields; only 12 completed, and only 3 matched the reviewed narrative facts. These failures remain archived.

The interpreter now sees only narrative/document descriptions, preserving array indices while removing structured defaults, history, dates, and inventory metadata that it previously copied into unsupported observations. Local presence labels explicitly distinguish present, explicitly denied, unresolved, and unmentioned. Focused task instructions follow the complete trusted policy, with a generic full-null example and cause/severity distinctions. The complete policy is still supplied; it is never treated as incident evidence.

The local writer generates summary, justification body, confidence label, and rationale. The application prefixes the computed route to the justification and maps the label to its agreed score. This upfront format keeps an application-owned routing label out of the model's choices; conflicting body text is still rejected. Dynamic schema choices enforce existing confidence consistency constraints, and shared validation remains in place. The application does not silently rewrite rejected model prose or select the best repeated answer.

Unknown geography now requests clarification and retains a potential exclusion, preventing Standard processing without asserting an actual exclusion. Standard-path reasoning/confidence references now include the checked inventory/history, dates, and structured coverage facts even when no gap is raised. New runs use reliability version `3.1.0` and reference strategy `application_checked_sources_v2`. Earlier outputs/prompt versions and their quality findings are not backfilled.

See `reports/evaluation/summary.md` and `comparison.json` for reviewed baseline/candidate results and remaining findings. The baseline application hashes resolve to the recorded Git revision in `baseline_provenance.json`; evaluator fingerprints/draft capture were introduced later and are not invented for older runs. Temperature-zero repeats and prompt tuning on this development suite do not establish generalization, model calibration, production fraud accuracy, or measured business benefit. Claim-officer review and broader real-world evaluation remain necessary.


Final refinements use v7 prompts, a generic competing-cause example, explicit late-reason status/correction guidance, and a conservative English denial-evidence guard. Hypothetical/negated policy conditions do not count as an affirmative claim that a reason is invalid. Archived affirmative invalidity statements remain rejected. One attempted batch was aborted by the source-change guard during a formatting correction; it is retained as incomplete and excluded from final metrics.
