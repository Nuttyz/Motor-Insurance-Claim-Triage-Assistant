# Actual runtime prompts

The canonical, versioned prompt templates are packaged with the application:

- [Interpretation v2](../src/claim_triage/resources/prompts/interpret_v2.md)
- [Explanation/confidence v2](../src/claim_triage/resources/prompts/explain_v2.md)
- [Local interpretation v3](../src/claim_triage/resources/prompts/interpret_ollama_v3.md)
- [Local explanation v3](../src/claim_triage/resources/prompts/explain_ollama_v3.md)

Version 2 adds a separate generic fire example (not an evaluation answer), minimal unique observations, and null character offsets for more reliable local-model grounding. Version 1 is retained for earlier attempt provenance; run metadata includes template hashes.

Local interpretation v3 uses named nullable observation slots to prevent duplicates structurally. The Ollama adapter validates this wire draft and converts it to the same `InterpretationDraft` used by the shared service; omitted offset fields become null. It does not deduplicate or repair invalid common drafts. Local explanation v3 uses exactly three ordered wire references, valid source/interpretation ID namespaces, and the actual computed routing ID as a required schema value. The application supplies these constraints before generation and still validates the returned citations and evidence. The generic example remains separate from the five evaluation cases. Earlier failed attempts are not successful model evidence.

`claim_triage.prompting.load_prompt()` reads these same files from source or an installed wheel,
records the template SHA-256, and appends the complete trusted policy plus the applied threshold.
Untrusted claim data is supplied separately as a user JSON payload. No expected case answers are loaded.
