# Runtime prompts

Current local templates are [interpretation v8](../src/claim_triage/resources/prompts/interpret_ollama_v8.md) and [explanation v8](../src/claim_triage/resources/prompts/explain_v8.md). Earlier versions are retained for historical evidence. Optional remote interpretation uses v3; paid verification is deferred.

The [prompt loader](../src/claim_triage/prompting.py) selects these templates. With v8, competing narrative accounts leave the cause unresolved. The extractor leaves both narrative-conflict labels empty for officer review. Python still compares supported facts with structured fields. The December 2 benchmark used v7.

Complete source policy and agreed interpretations precede the focused task. Narrative extraction receives only incident text and document descriptions, preserving evidence indices while excluding structured defaults/history. Presence, explicit denial, unresolved indicators, and unmentioned slots are distinct. A nullable event object prevents evidence from being attached to an unknown event. Generic examples are separate from evaluation targets.

The local writer generates a summary, explanation body, confidence label, and rationale from checked findings. Python prefixes the computed route and maps the ordinal score. Dynamic schema choices enforce existing confidence constraints; shared validation still rejects contradictions. Scoped inventory/geography/reason context preserves unknowns and conflicts. Corrections use safe codes and, where needed, concrete static guidance, never rejected prose as instructions.

Call traces hash actual complete instructions and dynamic schemas. No evaluation target is sent to the model. See [evaluation](../docs/evaluation.md) and [reliability](../docs/reliability.md) for measured results and limits; prompt changes do not establish general entailment or injection immunity.
