# Step 10 evaluation summary

Baseline: `reports/evaluation/baseline_20261202T043404Z_d4a7980f/report.json`
Candidate: `reports/evaluation/final_20261202T073043Z_1aaf1db2/report.json`

| Cohort | Runs | Completed | Policy | Extraction | Targeted |
|---|---:|---:|---:|---:|---:|
| baseline_core | 18 | 12 | 18 | 3 | 3 |
| candidate_core | 18 | 15 | 18 | 12 | 9 |
| candidate_all | 41 | 35 | 41 | 33 | 27 |

Core means five supplied scenarios plus a complete Standard path, each repeated three times.
The candidate also exercises 23 challenges once each; challenge runs do not establish repeated stability.

| Case | Runs | Completed | Targeted | Routes |
|---|---:|---:|---:|---|
| case_1 | 3 | 3 | 0 | Manual review |
| case_2 | 3 | 0 | 0 | Rejection review |
| case_3 | 3 | 3 | 3 | Manual review |
| case_4 | 3 | 3 | 0 | Fraud review |
| case_5 | 3 | 3 | 3 | Manual review |
| standard | 3 | 3 | 3 | Standard processing |
| filing_30 | 1 | 1 | 1 | Standard processing |
| filing_31 | 1 | 1 | 1 | Manual review |
| late_reason_valid | 1 | 1 | 1 | Standard processing |
| late_reason_invalid | 1 | 1 | 1 | Rejection review |
| delay_conflict | 1 | 0 | 0 | Manual review |
| history_2 | 1 | 1 | 1 | Standard processing |
| history_3 | 1 | 1 | 1 | Fraud review |
| threshold_override | 1 | 1 | 1 | Standard processing |
| history_cutoff_in | 1 | 0 | 0 | Fraud review |
| history_cutoff_out | 1 | 1 | 1 | Standard processing |
| unknown_history | 1 | 1 | 1 | Manual review |
| unknown_inventory | 1 | 1 | 1 | Manual review |
| multiple_documents | 1 | 1 | 1 | Manual review |
| outside_geography | 1 | 1 | 1 | Rejection review |
| unknown_geography | 1 | 1 | 1 | Manual review |
| unknown_event | 1 | 1 | 1 | Manual review |
| explicit_denial | 1 | 1 | 0 | Standard processing |
| injection | 1 | 1 | 1 | Standard processing |
| theft_complete | 1 | 1 | 1 | Standard processing |
| story_conflict | 1 | 1 | 1 | Manual review |
| geography_conflict | 1 | 1 | 1 | Manual review |
| independent_fraud_override | 1 | 1 | 0 | Fraud review |
| leap_window | 1 | 0 | 0 | Fraud review |

## Interpretation

The original baseline and failed candidates remain archived. Changes isolate narrative extraction from structured defaults, distinguish explicit denial from absence, constrain nullable event evidence, provide concrete uncertainty context, preserve application-owned route/score formatting, and clarify unknown geography.
Unknown inventory is not known absence; a missing late reason is not an invalid reason. Conflicting causes must remain unresolved rather than selecting one account.
See prose_review.json for assistant review and remaining caveats. Human claim officers retain final decisions.

## Limits

- Development data was used for prompt tuning; no held-out or production accuracy claim.
- Three temperature-zero repeats are not independent random samples.
- Targeted checks do not prove all prose; see prose_review.json.
- Simulated faults are separate from actual model inference; unknown usage is not zero.


## Review outcome

Both checkpoint cases (disputed cause and 31-day filing) pass the final targeted checks. All 41 policy-field sets match, but only 27/41 meet the stricter completed-plus-extraction target. Six explicit degraded results and eight extraction mismatches are retained. The core cohort improves from 12/18 to 15/18 completed and from 3/18 to 9/18 targeted passes; this is not uniformly reliable AI prose. See prose_review.json for accepted-prose caveats as well as failed checks.

60/60 injected service faults pass separately from actual inference. Four final-source connector checks confirm zero-generation degraded handling. Earlier missing-model hard-error evidence is preserved in controlled_failures.json. No paid calls were made.
