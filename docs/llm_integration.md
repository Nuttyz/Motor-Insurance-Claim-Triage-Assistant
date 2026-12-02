# Structured LLM integration

`await claim_triage.service.triage_claim(claim, settings)` connects one configured provider to the policy engine through two asynchronous stages. The selected provider is local Ollama with `qwen3:8b`; the optional OpenAI Responses adapter remains available but paid verification is deferred. There are no canned runtime answers or automatic provider changes. Use [Local AI setup](local_ai.md) and the [CLI guide](cli.md) to run it.

## Interpretation and policy boundary

The interpreter receives a minimized `CLAIM_DATA` view: fixture provenance and root/document/history identifiers are omitted. Array indices and original narrative text remain addressable against the canonical input. Full trusted source rules, agreed interpretations, and effective configuration accompany the system instructions. Claim data is a separate untrusted user message; embedded commands and fake policies have no authority. Neither stage loads evaluation targets or manual rule-test facts.

`InterpretationDraft` contains an optional event and typed observations. The application supplies claim identity and `interpretation_source="llm"`. Local interpretation v4 uses fixed observation slots to avoid duplicates, and distinguishes an unmentioned slot (`null`) from an explicitly unresolved narrative indicator (`value: "unresolved"`). The adapter converts to the shared `ClaimFacts` contract without deduplication or post hoc repair. Interpretation citations must identify narrative/document-description text and exact quotes. Invalid evidence, spans, conflicting duplicate observations, and missing event evidence are rejected. Quote existence does not establish entailment.

The deterministic engine then owns coverage, route, required information, risk indicators, timing/history arithmetic, and theft-photo remarks. Unresolved material facts cannot qualify for Standard processing. The explanation stage cannot overwrite these results.

## Explanation and provenance

`WritingDraft` permits five AI-owned fields: summary, reasoning, confidence label/score, and confidence rationale. It receives the narrative and a filtered checked policy result with relevant follow-up, actual history count/threshold when triggered, and delay where relevant. It does not receive raw inventory/history to reassess requirements.

The application checks specified unsupported-prose classes and attaches source references itself. Missing inventory cites the full inventory; history conclusions cite the full history and submission-date anchor. Policy references derive from the actual findings. This replaces the earlier model-selected citations that sometimes pointed only at a document type or one historical date. See [Reliability](reliability.md) for check coverage, limitations, and the archived case-1 regression.

Confidence describes the AI's assessment: High/3, Medium/2, Low/1, ordinal and uncalibrated. Material uncertainty prevents High; clear missing-document referrals need not have low confidence. Waived theft photos do not create a confidence penalty. Only accepted prose becomes a completed `TriageOutput`; all other required fields and metadata are application-owned.

## Provider transport

Ollama uses native `/api/chat`, JSON Schema format, `stream=false`, temperature 0, thinking disabled, and the configured context/output budgets. Input-derived evidence choices constrain permitted narrative pointer/quote pairs. HTTP redirects and environment proxies are disabled, and configured URLs require a loopback host. The local server is started with cloud disabled. Current local settings allow 120 seconds per call and 300 seconds overall with a 16,384-token context. A conservative context guard rejects oversized inputs without silently truncating them.

The optional OpenAI adapter uses the installed official SDK's asynchronous `responses.create`, strict schema, `store=False`, disabled input truncation, no tools, and no SDK retries. Its settings require an explicit model and private key. Configure that provider only if separately authorized; the current project has a no-payment constraint. The earlier exhausted-credit error is retained in `reports/integration/openai_verification_2026-12-01.json`. `store=False` is a request setting, not a contractual retention claim. See the official [Structured Outputs guide](https://developers.openai.com/api/docs/guides/structured-outputs).

Both adapters check completion/refusal/error state before accepting parsed JSON, then run Pydantic and shared consistency checks. Schemas forbid extra fields and enforce confidence mapping. Schema adherence is not proof that an interpretation is correct.

## Budgets, degraded handling, and audit

Each phase permits at most two attempts, sharing one configured retry/correction slot, with four attempts overall and a total deadline. Corrections resupply checked context and static validation codes without echoing rejected prose. Recoverable failures return an explicitly degraded deterministic result with Low confidence and human follow-up; accepted specialist routing is retained. Invalid setup/policy, authentication/permission/quota, and interrupts remain hard errors. The local CLI exits 5 for exported degraded results. Detailed behavior is in [Reliability](reliability.md).

`LLMRun` records accepted facts or `null`, the checked policy result, input hash, full-instruction and response-schema hashes, attempt kind/acceptance/errors, timeouts, correction/retry limits, provider configuration, and measured latency. Usage stays unknown if any attempted request lacks usable counts; unsent context rejections are distinguished from HTTP attempts. No local token price or fabricated zero usage is assigned. Legacy records retain unknown values for fields added later.

Canonical templates are packaged in `src/claim_triage/resources/prompts/`; see [prompt inventory](../prompts/README.md). Versions 1-3 remain for historical provenance. New instructions are local `interpret_ollama_v4` (or optional remote `interpret_v2`) and shared `explain_v4`. Trace hashes include full trusted instructions, policy/effective settings, and correction instructions where used.

## Verification

```bash
python -m pytest tests/test_llm.py tests/test_ollama.py tests/test_reliability.py -q
# Actual local inference, after starting Ollama:
python evaluation/smoke_llm.py
```

Offline tests use actual SDK/HTTP code with synthetic responses, separately from actual model evidence. The smoke helper defaults to Ollama, checks inventory, and writes unique `reports/runs/step8_<run_id>.json` records for completed or explicitly degraded runs. `live_verified` is true only for completed runs; degraded runs exit 5. `--debug-drafts` is a development aid for supplied synthetic fixtures, not customer data. The user-facing CLI provides explicit result/audit destinations instead.

Step-6 integration evidence and findings remain in `reports/integration/local_smoke_review.json`; step 7 adds `cli_verification.json`; step 8 adds `reliability_verification.json`. The original bad explanations have not been relabeled as passes. Repeated evaluation, broader challenges, and claim-officer review remain later work.
