# Reliability and degraded results

Step 8 adds checked prose, bounded correction, and a visible deterministic fallback to the shared service and local CLI. It does not add an approval decision or a general semantic verifier. See `reports/integration/reliability_verification.json` for reviewed local evidence; synthetic HTTP tests are recorded separately.

## Ownership and consistency

The interpreter extracts evidence-backed incident facts. Local interpretation v4 uses nine named slots: outer `null` means unmentioned; an object with `value: "unresolved"` means the narrative explicitly raises an uncertain indicator. Only claim narrative and document-description text may support interpreted facts. Structured dates, flags, inventory, and history remain inputs to the policy engine. Exact quotes and resolvable pointers are required. These checks cannot prove that a quoted sentence entails an extracted fact.

The policy engine owns coverage, routing, document gaps, risk flags, counts, and remarks. The explanation writer receives the narrative and a filtered checked result, rather than raw inventory/history that could invite it to invent new requirements. Triggered history facts include the actual count separately from the configured threshold. The writer returns only five fields: summary, reasoning, confidence label/score, and confidence rationale.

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

New CLI audits use artifact version `2.0.0`; the output contract remains `1.0.0`. New `LLMRun` records use `reliability_version: "2.0.0"` and `reference_strategy: "application_checked_sources_v1"`. They retain prompt/schema hashes, accepted facts or `null`, checked policy, limits, and each attempt's kind, safe validation codes, acceptance, and `request_attempted` flag. Prompt hashes cover actual trusted instructions, including policy and correction instructions.

`provider_requests` counts client generation attempts that reached the HTTP-call path, including failed connections; it does not establish server acceptance. A context guard rejected before sending is traced with `request_attempted: false` and excluded. Local inventory requests are separate. Aggregate usage is known only when every attempted generation request supplies usable counts. An unsent guard does not erase earlier measured usage; a failed/parsing-lost response is not assumed to consume zero tokens. Zero-request fallbacks retain unknown usage. No API price is assigned to local tokens.

Legacy audit fields default to unknown/legacy rather than being backfilled with invented acceptance or request data. Completed audits require runtime/model inventory; degraded audits may have `local_runtime: null` when preflight was unavailable. Audit exports contain the canonical claim and should be handled as claim data. Traces omit raw exceptions and rejected provider text.

## Verification scope

Offline tests inject schema/quote failures, corrections, retry/correction combinations, refusals, timeouts, context overflow, authentication failures, malicious approval prose, and export/runtime failures through actual service/provider code. These are controlled tests, not measured model accuracy or injection immunity. The five real local reruns are a single smoke per scenario, not the repeated evaluation planned for step 10. The evidence also retains development failures that exercised bounded degraded handling. No paid API calls are required.

Current evidence: 308 offline tests pass. The latest case 3/4/5 runs completed; case 1 degraded after repeated unsupported Low document-confidence rationale, and case 2 degraded after routing/conflict-prose checks. All five retain expected core policy fields. A case-4 correction repaired a numeric history error. A separate controlled unavailable endpoint produced zero generation attempts, unknown usage, and exit 5. Earlier successful outputs/corrections and development failures remain distinct in the report. An explicit-negation regression permits statements such as "no conflicting facts"; discarded live drafts are not retained, so the report does not infer their wording from an error code.

Human review of facts also found unsupported negative geography/third-party observations in some latest drafts. They have valid pointers/quotes but the quotes do not establish those denials; these fixture routes are unchanged. This is a remaining model-quality concern, not a clean semantic pass. The omitted severe-damage observation caught during development was restored by explicit extraction guidance, and its missing secondary risk flag now appears in the latest case 4. Broader extraction/entailment evaluation remains step 10.
