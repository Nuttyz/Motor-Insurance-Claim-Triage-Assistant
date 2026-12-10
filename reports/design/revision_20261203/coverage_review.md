# Section 3.1 design revision - 3 December 2026

The previous design grouped the assignment's topics under editorial page titles. Several topics were covered, but required details were implicit or scattered, and the required section structure was difficult to audit. This revision uses all eleven exact headings in the prescribed order, within eight pages. It does not assert that every topic was absent from the earlier document.

| Section 3.1 heading | Revised page | Review and clarification |
|---|---|---|
| 1. Business problem and pain points | 1 | Connect each stated pain point to expected value and a future pilot measure. Explicitly distinguish system latency from unmeasured officer/business savings. |
| 2. Target users and user journey | 1 | Name officer, supervisor and specialist roles; explain intake, review, clarification and reassessment. Separate normal claim processing from optional sample-case loading; identify the current UI limitation honestly. |
| 3. AI use case definition | 2 | Consolidate scope, input groups, all seven outputs, permitted labels, human decision boundary and measurable success criteria with actual current status. Grounding/interpretation targets are not all met. |
| 4. Conceptual solution design | 3 | Explain the business review pack and officer follow-up loop separately from implementation modules; retain routing precedence and distinct coverage/routing judgments. |
| 5. Technical architecture design | 3 | Map actual modules, interfaces, data sources, direct policy loading, optional audit/session storage, logging omissions and future integration boundaries. No retrieval/database/core-system service is invented. |
| 6. Model and technique selection | 4 | Explicitly identify LLM classification/extraction, deterministic rules and fixed orchestration; explain no RAG/trained fraud classifier/autonomous tool agent, alternatives and local-model tradeoffs. |
| 7. Data requirements | 4 | State origins and quality constraints for policy, claim data, dates, scoped history, geography and officer reason assessments. Retain the declared metadata table and explain type/status/quality/subject/description/provenance boundaries. |
| 8. Prompting / RAG / workflow design | 5 | Make trusted/untrusted structure, full-context grounding, extraction/explanation schemas, reference limits, correction/time/context bounds and completed/degraded/hard-error paths explicit. Retain the actual seven-field example. |
| 9. Evaluation method | 6 | State scenarios/repeats, separate expected answers, quality formulas/criteria, accuracy checks, assistant review method and lack of independent officer signoff. Show all six core repeated results, precision/recall and concrete error analysis. |
| 10. Risks and mitigation | 7 | Pair hallucination, privacy/security/injection, audit/explainability, availability, confidence/fraud misuse with controls and residuals. Preserve measured latency/usage and scoped USD 0 API fees; operating costs remain unmeasured. |
| 11. MVP scope and roadmap | 8 | Separate delivered capabilities from proposed UI separation, correctness work, insurer validation, future ingestion and production controls. Record reproducibility evidence and the need to refresh the frozen package after this revision. |

The retained diagrams show the officer journey, local architecture and interpretation/rules/explanation workflow. The PDF includes actual saved case-3 output, all-six-case repeated results and unchanged benchmark figures: 41 policy matches, 33 exact extractions, 35 completed/6 degraded and 27 combined targeted passes from 41 workflows.

**Confirmed scope:** form/JSON plus declared document metadata. No PDF/photo upload, OCR, image assessment or authenticity verification is claimed. No UI separation, model change, new inference, independent officer evaluation or improved benchmark score is claimed as delivered by this document revision.

**Version boundary:** the current canonical PDF/source are revised; the December-2 ZIP, checksums and historical QA remain unchanged. They contain the previous design. The new PDF/source can be reviewed now; a subsequent package refresh is needed before submitting this revision inside the ZIP.

See `verification.json` in this directory for source/PDF hashes, exact-heading/page checks, actual-data comparisons and all-page visual review. The previous snapshot hashes are retained in `previous_snapshot.json`.
