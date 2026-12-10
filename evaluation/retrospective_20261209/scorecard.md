## Retrospective rubric review of December 2 outputs

Review added December 9, 2026. Each automated column counts runs out of three for the named case. The [saved batch](evaluation/final_20261202T073043Z_1aaf1db2/report.json) contains identical assessment text and extracted facts across the three repeats of each supplied case, so each row receives one retrospective score. These scores are assistant judgments under the [rubric in the appendix](#appendix-retrospective-output-quality-rubric). Independent claim-officer review remains outstanding.

| Case | Policy match | Exact extraction | AI completed | Combined pass | Reviewer score | Critical finding |
|---|---:|---:|---:|---:|---:|---|
{summary_rows}

A combined pass requires matching policy fields, exact narrative extraction and completed processing in the same run. The earlier 27/41 figure also includes three Standard-processing runs and 23 challenge runs.

| Case | Grounding | Policy | Completeness | Consistency | Confidence | Clarity | Basis for deductions |
|---|---:|---:|---:|---:|---:|---:|---|
{dimension_rows}

**Follow-up on case 2.** With the revised local v8 prompts, one December 8 run completed with Rejection review and High/3 confidence. The three December 2 fallbacks remain in the five-case totals above. A repeated v8 evaluation would show whether the improvement holds across runs. [December 8 case-2 record](revisions/conflict_scope_v3_20261208/verified_case2.run.json)

To reproduce the historical results from the current working copy, use `--check`. It verifies the frozen evidence and generated reports. Add `--verify-source` on the historical checkout to compare source and evaluator hashes as well.

The [December 9 v8 rerun](evaluation/v8_core_review_2026-12-09.md) records subsequent results for the same five cases and the Standard case.
