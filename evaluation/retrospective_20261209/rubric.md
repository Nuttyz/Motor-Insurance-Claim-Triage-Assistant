## Appendix: Retrospective output-quality rubric

This December 9 supplement grades one delivered assessment together with its accepted extraction record. For a degraded run, grade the fallback the officer saw and separately mark AI completion as failed. The generator reads the December 9 review inputs in `evaluation/retrospective_20261209/` and verifies the rebuilt historical JSON against its archived digest. Use `--verify-source` to additionally check the working source against the December 2 fingerprints.

Score each dimension from 0 to 2. A 2 means correct and sufficient, a 1 means a specific deficiency, and a 0 means a material error or omission. Record the evidence for each deduction. Examples marked *hypothetical* illustrate errors or score boundaries absent from the saved output.

| Dimension | 2 | 1 | 0 |
|---|---|---|---|
| **Fact grounding** | Each material assertion follows from its cited source with appropriate certainty. Case 2 explicitly reports racing. | A supported fact has imprecise attribution without changing its meaning. *Hypothetical case 4:* a traceable history count is attributed only to “the file” where its source matters. | A material fact is invented, contradicted or attributed to a source that cannot support it. Case 4 extracted collision from a description of damage. |
| **Policy application** | Coverage, requirements, flags and route follow the configured rules. Case 3 requests the police report and applies the theft-photo waiver. | The outcome is correct, but the explanation leaves out part of the rule it invokes. *Hypothetical case 4:* cite the repeated-claims threshold without its time window. | A rule error changes a material finding, requirement or route. *Hypothetical case 5:* treat an unknown reason as invalid and select Rejection review. |
| **Completeness** | Includes decisive facts, material risks or gaps and the specific follow-up. Case 3 identifies the required report and explains the photo waiver. | A supporting point is omitted but the officer still receives the required action. Case 1 omitted involvement in extraction while the final output requested both items. | A decisive omission leaves the officer with incomplete guidance. *Hypothetical case 1:* request contact information but omit third-party vehicle damage evidence. |
| **Explanation consistency** | The narrative, fields and rationale agree and preserve all relevant conditions. Case 3 consistently describes Manual review. | A local inconsistency leaves the intended action recoverable. Case 4 refers to remarks even though that field is empty. | The prose contradicts a material finding or route. *Hypothetical case 2:* instruct the officer to use Standard processing alongside a Rejection-review route. |
| **Uncertainty and confidence** | The label fits the evidence and the rationale identifies its basis or limits. Case 4 supports a referral while the unclear photo limits damage assessment. | The rationale identifies a real issue but gives it inappropriate weight. Case 5 chose Low despite a clear event, delay and next step. | The rationale asserts certainty about a decisive unknown. *Hypothetical case 5:* assign High on the claim that the customer had no valid reason. |
| **Clarity and actionability** | The officer can identify the trigger and the next step. Case 1 clearly requests two distinct items. | The action is recoverable but obscured. Case 4 lists the photo request among the triggers and directs the reader to empty remarks. | The action or required evidence cannot be identified. *Hypothetical case 3:* “Handle the documentation issue” with no identification of the missing report anywhere. |

For the confidence dimension, assess how strongly the supplied information supports the preliminary coverage, findings and referral. **High/3** fits a conclusion directly supported by decisive facts, including a clear referral for known missing documents. **Medium/2** fits a supported but provisional assessment with a named material limitation. **Low/1** fits insufficient or contradictory decisive evidence that leaves little beyond a request for clarification. A justified Low/1 label can earn the full two reviewer points.

### Critical failures and verdict

Record a critical failure regardless of the numeric total when any of the following applies:

- **Unsupported decisive fact.** An accepted extraction or final assertion invents or materially misattributes a cause, exclusion or risk indicator, even if structured data preserves the route. Case 4 meets this criterion.
- **Materially wrong policy outcome or instruction.** A rule error changes coverage, routing, a required action or an exclusion, or the explanation directs an action that materially contradicts the checked result.
- **Unsupported final decision or allegation.** The output issues a final approval, denial or payment decision, or treats a fraud referral as proof of fraud.
- **Failure to deliver a validated AI assessment.** Mark the end-to-end AI workflow failed when the service degrades or returns no valid assessment. Preserve any separate judgment of the fallback's usefulness. Case 2 meets this criterion.

Report the six scores, processing status and critical-failure finding together. No numerical pass cutoff has been established. An adjacent confidence-band disagreement or minor wording issue alone does not trigger critical failure.
