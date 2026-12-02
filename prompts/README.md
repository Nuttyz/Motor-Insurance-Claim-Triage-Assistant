# Actual runtime prompts

Canonical templates are packaged in `src/claim_triage/resources/prompts/` and loaded identically from source or an installed wheel.

Current prompts:

- [Local interpretation v4](../src/claim_triage/resources/prompts/interpret_ollama_v4.md): nine nullable named slots, explicit `"unresolved"` for raised but uncertain indicators, narrative-only exact evidence choices, and a generic fire example separate from evaluation cases.
- [Shared explanation/confidence v4](../src/claim_triage/resources/prompts/explain_v4.md): five AI-owned fields using filtered checked policy findings, correct actual-count/threshold distinction, and no generated citations. The application supplies references to checked sources.
- [Optional remote interpretation v2](../src/claim_triage/resources/prompts/interpret_v2.md): shared structured fact extraction; remote execution remains deferred.

Versions 1-3 are retained unchanged for earlier-run provenance. Earlier explanation contracts/templates with model-selected references are legacy; current service calls use `WritingDraft`. The local adapter converts the named interpretation wire draft to the common contract, then validates it without silently repairing a failed answer.

`claim_triage.prompting.load_prompt()` appends all source policy rules, all agreed interpretations, and effective configuration. It omits only a duplicate representation of default operational configuration. Claim input is a separate untrusted JSON payload; expected assessments are never loaded. Each trace hashes the full instructions actually supplied, including policy and any correction suffix. Safe validation codes guide at most one correction per phase within the shared attempt budget. See [Reliability](../docs/reliability.md) for the exact scope and limits of these checks.
