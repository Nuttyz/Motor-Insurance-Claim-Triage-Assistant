# Reliability and degraded results

The shared service, local CLI and UI use targeted prose checks, bounded correction and visible deterministic fallback. These are checks for specified failure classes, not a general semantic verifier or final claim decision. Current findings are in the [results report](../reports/test_results.md); the earlier step-8 smoke remains historical in `reports/integration/reliability_verification.json`.

## Ownership and consistency

The interpreter extracts evidence-backed incident facts. Local interpretation v7 uses nine named slots: outer `null` means unmentioned; an object with `value: "unresolved"` means the narrative explicitly raises an uncertain indicator. Present and explicitly denied indicators are separate; negative observations need an English denial cue in their evidence. The event object is nullable and must not carry evidence when absent. Full policy precedes focused instructions. The denial check is conservative, not proof of entailment. Only claim narrative and document-description text may support interpreted facts. Structured dates, flags, inventory, and history remain inputs to the policy engine. Exact quotes and resolvable pointers are required. These checks cannot prove that a quoted sentence entails an extracted fact.

The policy engine owns coverage, routing, document gaps, risk flags, counts, and remarks. The explanation writer receives the narrative and a filtered checked result, rather than raw inventory/history that could invite it to invent new requirements. Triggered history facts include the actual count separately from the configured threshold. The local v7 writer returns four fields: summary, justification body, confidence label and confidence rationale. Python prefixes the computed route and maps the label to its ordinal score. Shared `WritingDraft` remains five fields; optional remote wire output uses that shared schema. Rejected local prose is not silently rewritten. Scoped inventory/geography/late-reason context preserves unknowns and conflicts.

Before accepting prose, targeted checks reject explicit routing contradictions, unsupported policy IDs, irrelevant police/document/history/late-reason requirements, invented conflicts, selected coverage contradictions, waived theft photos being demanded, unknown late reasons asserted invalid, incorrect numeric prior-claim counts, unsupported confidence, and final-decision language. A clear missing-document referral alone does not justify Low confidence. These are conservative checks for specified failure classes, including the archived case-1 police-report error; paraphrases and subtle unsupported statements can still escape them. Human review remains required.

The application attaches citations from the checked findings. Missing-inventory conclusions cite the inventory, and history conclusions cite the full history plus the submission-date anchor, rather than one document type or historical date. Canonical string evidence receives an exact quote; containers are referenced by pointer. These are provenance links for the checked assessment, not model-selected proof of every sentence. The original step-6 outputs and their quality findings are retained unchanged.

## Bounded attempts and context

`MAX_RETRIES` and `MAX_CORRECTIONS` each accept 0 or 1. Each phase has one shared second-attempt slot: `1 + max(MAX_RETRIES, MAX_CORRECTIONS)`. A transient retry consumes the same slot a correction would use, and conversely. Interpretation and explanation together permit at most four attempts. SDK retries are disabled. Per-call timeouts, a monotonic overall deadline, and bounded transient backoff apply throughout.

Only transient transport/rate/server failures are retryable. Invalid structured output or failed consistency checks may receive one correction. Refusals and incomplete responses are not repeatedly regenerated. A correction resupplies trusted context plus safe validation codes; it does not echo rejected prose or silently edit the answer. If interpretation never validates, no model facts are retained. If explanation fails, accepted interpretation remains available to deterministic checks.

Before local generation, a conservative UTF-8 byte upper bound for system/user text, the output allowance, and a 512-token chat-template reserve must fit `OLLAMA_CONTEXT_LENGTH`. This targets the selected Qwen byte-BPE model/default template; it is not exact tokenization or support for arbitrary custom templates. It can reject inputs that would actually fit. Inputs are never silently truncated. The 1 MiB CLI file bound is a parsing limit, not model capacity. Two duplicate configuration representations are reduced to the effective one in prompts; all source rules and agreed interpretations remain present.

## Explicit fallback

Recoverable runtime/generation/validation failures produce:

- `processing_status: "degraded"`, `generation_mode: "deterministic_fallback"`, and a safe `fallback_reason`;
- Low/1 confidence and a deterministic summary/reasoning that identifies the unavailable assessment;
- policy checks using only structured input and accepted interpretation, with no reuse of rejected prose;
- Cannot determine coverage when interpretation is unavailable, unless an independent known exclusion supports a conclusion;
- a supported Rejection/Fraud review route where reliable facts establish it, otherwise Manual review. An unverified Standard path is changed to Manual review.

The CLI prints a DEGRADED banner in text mode, exports the valid result/audit, writes a safe degraded status to stderr, and exits **5**. JSON stdout stays a valid `TriageOutput`. Callers must inspect the exit code/status rather than treating every JSON object as completed AI assessment. An unavailable local server can produce a zero-generation fallback; it never causes a cloud call.

Invalid input/configuration/policy, invalid or missing model inventory, authentication/permission/quota failures, unexpected application failures, export errors, and interrupts remain visible hard errors. Exports preserve existing files. A hard error does not become a fabricated completed result.

## Audit and accounting

New CLI audits use artifact version `2.0.0`; the output contract remains `1.0.0`. New `LLMRun` records use `reliability_version: "3.2.0"` and `reference_strategy: "application_checked_sources_v2"`; historical records retain their original versions. They retain prompt/schema hashes, accepted facts or `null`, checked policy, limits, and each attempt's kind, safe validation codes, acceptance, and `request_attempted` flag. Prompt hashes cover actual trusted instructions, including policy and correction instructions.

`provider_requests` counts client generation attempts that reached the HTTP-call path, including failed connections; it does not establish server acceptance. A context guard rejected before sending is traced with `request_attempted: false` and excluded. Local inventory requests are separate. Aggregate usage is known only when every attempted generation request supplies usable counts. An unsent guard does not erase earlier measured usage; a failed/parsing-lost response is not assumed to consume zero tokens. Zero-request fallbacks retain unknown usage. No API price is assigned to local tokens.

Legacy audit fields default to unknown/legacy rather than being backfilled with invented acceptance or request data. Completed audits require runtime/model inventory; degraded audits may have `local_runtime: null` when preflight was unavailable. Audit exports contain the canonical claim and should be handled as claim data. Traces omit raw exceptions and rejected provider text.

## Verification scope

The current suite has 368 passing offline tests. It exercises actual service/provider code with synthetic transports, including schema/quote failures, retry/correction combinations, refusals, truncation, timeouts, context overflow, authentication failures, malicious approval prose, export/runtime failures and report integrity. The final repeated [simulated provider fault series](../reports/evaluation/faults_aa3479ae.json) passed 60/60 checks with zero HTTP/inference; synthetic token/timing values are excluded from actual-model metrics. [Four final-source connector checks](../reports/evaluation/current_controlled_failures.json) verified unavailable runtime and unsent context rejection, all explicitly degraded with zero generation and unknown usage. Neither denominator is a model-accuracy sample.

The final actual local batch has 41 workflows: 35 completed, six degraded, 41/41 policy matches, 33/41 exact extraction and 27/41 combined targeted passes. Case 2 degrades on all three repeats under conservative conflict-prose checks; history_cutoff_in and leap_window also degrade; delay_conflict rejects a validity statement and blocks its oversized correction before sending. Supported policy/referral findings remain visible. Eighteen corrections were sent and one was unsent; 100 actual generation attempts appear among 101 trace entries.

Original checkpoint cases story_conflict and filing_31 now pass their targeted checks. Hypothetical/negated late-reason policy conditions are distinguished from affirmative invalidity assertions. Remaining issues include omitted third-party involvement/explicit denial, inferred unstated causes, and accepted prose that invents uncertainty or references empty remarks. Standard-path wording may imply document verification is unnecessary. Exact quotes/pointers do not prove entailment; correct policy fields and stable routes can mask interpretation/prose errors.

See [full actual results](../reports/test_results.md), [detailed prose review](../reports/evaluation/prose_review.json) and [limitations](limitations.md). Step-6/7/8 smoke outputs retain their original prompts/failures and are not backfilled. Current evaluation retains diagnostic rejected drafts separately; final outputs and accepted facts remain authoritative. The older step-8 report did not retain discarded live drafts, so no wording is inferred for those historical drafts from validation codes alone. All assessments remain preliminary and require human decisions.

## December 8 revision: bounded conflict wording and deferred narrative labels

Reliability 3.2.0 uses local interpretation/explanation v8 and optional remote interpretation v3. The wording guard recognizes bounded English negatives such as “absence of conflicting information”. It checks other conflict mentions separately, rejects unsupported positive conflict claims, and rejects denials when checked findings contain a conflict. Ambiguous or complex phrasing can still require correction: this is a conservative wording check, not semantic proof or narrative conflict detection. Correction guidance asks for a direct justification from checked findings.

Automated `conflicting_information` and `material_story_inconsistency` detection is deferred pending insurer-approved definitions, materiality criteria and independently reviewed examples. Legacy schema slots remain compatible but prompts request null/omission, the service removes these observations from effective interpreted facts, and the rule engine ignores them defensively. No replacement narrative keyword classifier is introduced. `suspicious_pattern` must not act as a proxy for either deferred label.

Objective checks remain: reported delay versus dates, claim-history count versus scoped records, and structured values versus supported extracted event/geography/third-party facts. Such discrepancies request clarification, subject to existing specialist-route precedence. Officer assessment remains necessary for disputed accounts even when the automated route is Standard processing. The UI and readable CLI disclose the scope. The supplied source policy rules remain unchanged.

The December 2 41-workflow batch and its metrics are historical, pre-revision evidence. This revision has not established a new real-model benchmark or confidence calibration. Offline regressions check both saved case-2 drafts and conflict bypass/denial cases.

The [December 8 verification record](../reports/revisions/conflict_scope_v3_20261208/verification.json) records 382 passing offline tests, lint, preserved v2 hashes, artifact review and one completed local case-2 run at High/3. This single local run is separate from the historical batch and does not establish broader accuracy.
