# Core code reading guide

This guide is a short path through the functions that run one claim. The
function docstrings describe their inputs, outputs, boundaries, and failure
behavior; read the code beneath each docstring for implementation details.

## Data flow

```text
ClaimInput (claim)
    │
    ├─ narrative_context → limited story → interpretation model
    │                                      → ClaimFacts (facts)
    │
    └───────────────────────────────┐
                                    ▼
                         evaluate_claim + policy
                                    │
                                    ▼
                         PolicyCheckResult (result)
                                    │
                     explanation_context + reference_plan
                                    │
                                    ▼
                              explanation model
                                    │
                         check_writing → _assemble
                                    │
                                    ▼
                      LLMRun with TriageOutput
```

`claim` is the original structured input. `facts` contains accepted,
evidence-linked observations from narrative text. `result` contains Python's
policy findings. The model-written explanation is checked before it becomes
part of the officer-facing output.

## Suggested reading order

| Order | Function | What to learn |
|---|---|---|
| 1 | [`triage_claim`](../src/claim_triage/service.py) | Select and close the provider; expose the public entry point. |
| 2 | [`_triage`](../src/claim_triage/service.py) | Follow the two model calls with policy checks between them. |
| 3 | [`narrative_context`](../src/claim_triage/prompting.py) and [`load_prompt`](../src/claim_triage/prompting.py) | See which claim data the interpreter receives and how trusted instructions are built. |
| 4 | [`_StageRunner.run`](../src/claim_triage/service.py) and [`_validate_interpretation`](../src/claim_triage/service.py) | Understand bounded attempts and the acceptance checks for model facts. |
| 5 | [`evaluate_claim`](../src/claim_triage/rules.py) | See how Python calculates coverage, gaps, risks, and route. |
| 6 | [`explanation_context`](../src/claim_triage/reliability.py) and [`reference_plan`](../src/claim_triage/reliability.py) | See what the writer receives and how sources are linked. |
| 7 | [`check_writing`](../src/claim_triage/reliability.py) and [`_assemble`](../src/claim_triage/service.py) | See the final prose checks, fallback, output, and audit metadata. |

## Documentation convention

Core docstrings use a short summary followed, where useful, by `Args`,
`Returns`, and `Raises` sections. They describe the contract and important
limits instead of repeating each code statement. Internal rule helpers can
stay brief because `evaluate_claim` is the policy entry point. When changing a
function's contract, update its docstring in the same change.

For a concrete example of `claim`, `facts`, `result`, and final output, compare
the [saved theft input](../reports/evaluation/final_20261209T155433Z_745a472f/case_3_repeat_1.input.json)
with its [saved run](../reports/evaluation/final_20261209T155433Z_745a472f/case_3_repeat_1.run.json).
