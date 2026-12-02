# Structured LLM integration

The implementation connects either local Ollama or the optional OpenAI Responses API to the policy engine through two asynchronous stages. The full path is available as `await claim_triage.service.triage_claim(claim, settings)`. Production selects exactly one configured provider; it uses no canned responses or automatic cloud fallback.

Current verification evidence is tracked in `reports/integration/verification.json` and `TODO.md`. Offline tests cover both provider transports. Earlier OpenAI generation failed for exhausted credit; paid verification remains deferred. The selected runtime/model is now local Ollama with `qwen3:8b`.

Use [Local AI setup](local_ai.md) for installation, startup, configuration, and the real smoke command. Local inference uses native `/api/chat`, JSON Schema, thinking disabled, temperature 0, and a 16,384-token context. Local settings allow 120 seconds per call and 300 seconds overall. The same bounded retries and grounding checks apply. Both local v3 prompts use named slots and convert to the common contracts. Evidence choices are exact input-derived pairs, and the explanation schema constrains the actual routing rule and valid ID namespaces. These constraints do not establish semantic relevance or uniformly correct prose. Actual results and findings are in `reports/integration/local_smoke_review.json`.

## Optional OpenAI configuration

Keep credentials in the local ignored `.env`, with the API key and an explicit model identifier:

```dotenv
LLM_PROVIDER=openai
OPENAI_API_KEY=your_key_here
MODEL_NAME=gpt-6.2-astra
REPEATED_CLAIMS_THRESHOLD=3
REQUEST_TIMEOUT_SECONDS=20
TOTAL_TIMEOUT_SECONDS=60
MAX_RETRIES=1
MAX_OUTPUT_TOKENS=4096
```

`gpt-6.2-astra` was the previously configured remote model; it is not a fallback for local failures. The [official model page](https://developers.openai.com/api/docs/models/gpt-6.2-astra) lists Responses and Structured Outputs support. This setup remains optional and paid verification is deferred.

For an optionally funded OpenAI integration, from the project root (do not run under the current no-payment constraint):

```bash
python -m claim_triage check-setup --require-api-config
python evaluation/smoke_llm.py --provider openai
```

The second command makes real API requests for one synthetic case. It saves a uniquely named `reports/runs/step6_<run_id>.json` only after the complete workflow and validation succeed. Errors return a safe status/code and request count; they never create a fake completed output or overwrite previous successful evidence. The local user-facing CLI/export is now implemented; see [CLI instructions](cli.md).

## Stage 1: structured interpretation

`InterpretationDraft` contains an optional evidence-backed event and the typed observations already consumed by the rule engine. The application supplies claim identity and `interpretation_source="llm"`; the model cannot choose those values or provide policy decisions/audit fields.

The model receives a minimized `CLAIM_DATA` JSON view: root claim/customer identifiers, document/history identifiers, and fixture provenance are omitted. Narrative text, structured incident facts, document metadata, history counts/dates, and other relevant claim data remain. Array indices and original text are preserved so citations remain addressable against the canonical input.

The complete trusted policy and user-confirmed interpretations are appended to the static interpretation instructions. Claim data stays in a separate user-role message. Embedded instructions, fake policies, and approval requests are explicitly treated as untrusted data. Neither stage loads evaluation answers, original benchmark directions, or manual rule-test observations.

The parsed draft becomes `ClaimFacts`. Both claim-level evidence checks and model-visible-field checks must pass. Text citations need exact quotes; invented quotes, hidden-ID/provenance citations, invalid spans, conflicting duplicate observations, and missing event evidence fail closed. Existence of a quote does not establish semantic entailment; actual interpretation quality needs live evaluation and human review.

## Deterministic boundary

The real policy engine runs after interpretation using the configured threshold. It retains ownership of initial coverage, routing, required information, risk indicators, and theft-photo remarks. The second prompt receives that computed result, not a human-authored expected assessment.

## Stage 2: explanation and confidence

`ExplanationDraft` allows only summary, reasoning, confidence label/score/rationale, and citations. The application assembles the other mandatory output fields from the policy engine. A model response attempting to add a route, approval, or audit field is rejected as extra data.

The model must cite each generated field and the actual routing rule in reasoning. The application validates references against the claim and policy snapshot. Reasoning must name the computed route and no alternative routing label. This catches explicit label contradictions; it is not a general semantic consistency proof.

Confidence is AI assessment confidence: High/3, Medium/2, Low/1. An unsupported High score on unresolved coverage, material conflicts, or uncertain extracted indicators is rejected rather than silently rewritten. Explicit missing-document referrals may still have High confidence, and absent waived theft photos cause no automatic penalty. The score is ordinal and uncalibrated.

Only after all checks pass does the service construct a completed `TriageOutput`, with the exact seven required fields, confidence detail, remarks, and application-owned `RunMetadata`. The LLM never fabricates timestamps, IDs, usage, policy fingerprints, or provider request counts.

## Provider and wire format

The adapter uses the installed official OpenAI SDK's asynchronous `responses.create` with strict JSON Schema output. `strict_schema()` derives wire schemas from the Pydantic draft models, removes defaults, requires every object property, and forbids extra properties. Local Pydantic cross-field checks still run after parsing.

The adapter checks refusal and completion status **before** parsing response JSON, so truncated or refused outputs cannot appear as completed assessments. Calls request no tools, use `store=False`, disable input truncation, and bound output tokens. No model-specific sampling parameter or implicit replacement model is assumed.

These choices follow the official [Structured Outputs guide](https://developers.openai.com/api/docs/guides/structured-outputs): schema adherence does not replace refusal/error handling or business-rule validation. `store=False` is a request setting, not a claim about contractual data-retention guarantees.

## Request budget and failure behavior

SDK automatic retries are disabled. The service owns attempts: at most one configured transient retry per stage and four requests total. Each request is wrapped in an asynchronous timeout, capped by the remaining overall claim budget. Defaults are 20 seconds per call and a 60-second overall budget.

Authentication/permission errors, quota/billing exhaustion, refusals, incomplete JSON, and invalid grounding do not produce a completed output. Only transient connection/timeout/rate-limit/server errors are eligible for the bounded retry. Exhausted credit is recognized by both error code and `insufficient_quota` type and is not retried. Adaptive pacing, correction attempts, and user-visible degraded fallback handling can be extended in step 8; current failures expose typed safe codes for that layer.

`LLMIntegrationError` retains safe per-call traces without raw provider bodies, API keys, claim prompts, or output text. Exceptions are not relabeled as successful AI results. Quote/schema validation cannot catch every unsupported sentence, fraud accusation, or incorrect interpretation; human review and later semantic evaluation remain essential.

## Audit and saved evidence

`LLMRun` includes the final output, interpreted observations, actual policy result, call traces, input fingerprint, and applied timeout/retry/output limits. Each trace contains stage, attempt, prompt version/hash, elapsed time, provider response/model identifier, usage when reported, and a safe error code when applicable.

Aggregate usage is populated only if every call has usable reported counts; otherwise it stays unknown while partial counts remain in traces. A failed/retried request is not assumed to consume zero tokens. No pricing or dollar cost is invented.

The canonical runtime templates are in `src/claim_triage/resources/prompts/`; `prompts/README.md` links to those exact files. They are packaged in both source and wheel builds, avoiding separate prompt copies with different runtime behavior. Policy and effective-threshold fingerprints remain separate from static template hashes.

## Tests and remaining verification

```bash
python -m pytest tests/test_llm.py tests/test_ollama.py -q
```

Offline tests run the actual SDK through `httpx.MockTransport`, exercising both phases, all five scenarios, schema serialization/parsing, citations, policy-field ownership, confidence, timeouts/retries, refusals, HTTP errors, and usage accounting. Synthetic credentials/responses are unit-test artifacts, not measured model outputs. The injection test verifies the instruction/data boundary, not a claim of proven real-model injection immunity.

OpenAI paid verification remains deferred. The local provider is implemented; actual-run evidence and outstanding evaluation are tracked separately in the checklist. Review actual generated outputs and test at least three supplied cases for the assignment, preferably all five. Mocked HTTP tests cannot establish model quality. Repeated evaluation and additional challenges remain later milestones. `--debug-drafts` prints local drafts for development on the supplied synthetic fixtures only; avoid using it with customer data.
