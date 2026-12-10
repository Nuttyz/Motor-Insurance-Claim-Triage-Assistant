# Structured LLM integration

`await claim_triage.service.triage_claim(claim, settings)` runs two asynchronous phases using exactly one provider. The selected provider is local Ollama `qwen3:8b`. The optional OpenAI adapter is retained and tested with simulated HTTP; paid verification remains deferred. There is no automatic cloud fallback.

## Fact interpretation

Local interpretation v7 receives narrative and document-description text only. Structured defaults, IDs, dates, inventory decisions, history, and fixture provenance are excluded. Original indices remain addressable against canonical input. Full trusted source policy/interpretations precede focused instructions; claim data is a separate untrusted message, and evaluation targets are never loaded by the service.

The local schema uses a nullable event object with nonempty evidence when present. Observation labels distinguish present, explicitly denied, unresolved, and unmentioned. Conversion preserves the shared `InterpretationDraft`/`ClaimFacts` contracts. Exact evidence validation rejects fabricated/hidden references. A conservative English denial-cue check rejects negative observations without explicit denial evidence; it does not classify policy outcomes and is not a general entailment verifier. Other languages/paraphrases can require manual fallback.

Python applies all policy/document/time/history checks. Coverage, routing, gaps, risks, and remarks remain application-owned. Unknown geography requires confirmation and cannot qualify for Standard processing. An ordinary conflicting-information flag is distinct from a fraud allegation.

## Explanation and confidence

The local writer returns summary, justification body, AI confidence label, and rationale. The application prefixes the computed route and maps High/Medium/Low to 3/2/1. These are predefined formatting operations, not post hoc repairs of rejected text. Contradictory body text still fails validation. Shared `WritingDraft` remains five fields; optional remote output uses that shared schema directly.

The writer receives filtered checked findings plus relevant uncertainty/conflict context. Local schema confidence choices reflect the same constraints enforced by shared validation: no High for material uncertainty and no Low solely for clear missing-document gaps. Labels remain AI self-assessments, ordinal and uncalibrated. Hypothetical or negated exclusion conditions differ from an affirmative assertion of invalidity.

Application-owned references link to checked inventory/history, date anchors, and structured coverage facts, including complete Standard cases. Exact pointers/quotes establish provenance, not truth of every generated sentence. Human review remains necessary.

## Transport, limits, and audit

Ollama uses native `/api/chat`, JSON Schema, no tools, thinking false, temperature 0, and local loopback HTTP with proxies/redirects disabled. Current settings use context 16384, output 4096, request timeout 120 seconds, and total 300 seconds. A conservative byte-based context guard prevents silent truncation and can reject inputs that would fit.

The service shares one retry/correction slot per phase, caps attempts at four, and enforces a monotonic deadline. Recoverable failures return explicit deterministic degraded Low-confidence results; reliable specialist referrals remain, while unverified Standard processing becomes Manual review. Invalid setup/policy, authentication/permission/quota, and interrupts remain hard errors. See [reliability](reliability.md).

New runs use reliability version 3.2.0 and `application_checked_sources_v2`. Audit records retain accepted facts, policy result, actual instruction/schema hashes, attempt acceptance/error codes, configuration, and measured timing/usage. Unsent guards are distinguished from attempted HTTP generation. Missing usage remains unknown. Earlier artifacts retain their actual old versions.

See [local setup](local_ai.md), [CLI](cli.md), [Streamlit](streamlit.md), and [repeated evaluation](evaluation.md). Actual evaluations and simulated faults are explicitly separate; neither correctness on a small development suite nor temperature-zero repetition establishes production accuracy.
