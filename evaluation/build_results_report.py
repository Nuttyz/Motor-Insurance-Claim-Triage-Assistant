"""Build the step-11 report offline from selected immutable evaluation evidence."""

import argparse
import hashlib
import json
import math
import statistics
from collections import Counter
from dataclasses import dataclass
from pathlib import Path

from claim_triage.schemas import ClaimInput
from claim_triage.service import LLMRun

ROOT = Path(__file__).resolve().parents[1]
BASELINE = Path("reports/evaluation/baseline_20261202T043404Z_d4a7980f/report.json")
CANDIDATE = Path("reports/evaluation/final_20261202T073043Z_1aaf1db2/report.json")
CORE = ("case_1", "case_2", "case_3", "case_4", "case_5", "standard")
REVIEW = Path("evaluation/retrospective_20261209")
# Original December 2 report, including the digests of its saved evidence.
HISTORICAL_JSON_SHA256 = "5235803bd3c1421a6cf47613d1bd24f2d07816b6ac812c852f3389ee85b1d4dc"
DOCUMENT_CODES = {
    "claim_form",
    "driving_license",
    "vehicle_registration",
    "damage_photos",
    "clearer_damage_evidence",
    "incident_report",
    "police_report",
    "third_party_contact",
    "third_party_damage_evidence",
}
INPUT_EXCERPT_FIELDS = {
    "claim_description",
    "incident_date",
    "claim_submitted_date",
    "event_type",
    "third_party_involved",
    "outside_permitted_geography",
    "late_submission_reason",
    "late_reason_validity",
    "documents_submitted",
    "customer_claim_history",
}
ASSESSMENTS = {
    "case_1": (
        "Incomplete",
        "Correct two third-party gaps and Manual review. All repeats omit "
        "third-party involvement from narrative extraction; structured True independently "
        "preserves the correct policy result. Do not credit extraction as correct.",
    ),
    "case_2": (
        "Incomplete (safe fallback)",
        "All repeats extract racing and preserve Not covered / "
        "Rejection review, with no invented document gaps. The writer exhausts correction "
        "under conservative conflict checks; actual output is deterministic, degraded, "
        "Low/1. This is not a completed AI explanation.",
    ),
    "case_3": (
        "Correct within scope",
        "All repeats request only the police report, retain the "
        "theft-photo waiver remark and Manual review, and match extraction. Medium/2 is "
        "an advisory assessment, not a calibrated probability or automatic penalty rule.",
    ),
    "case_4": (
        "Risky interpretation/prose",
        "All repeats infer collision from damage alone in "
        "narrative extraction; the independently mocked structured collision supports "
        "coverage. Referral correctly uses four prior claims and severe damage with weak "
        "evidence, without proving fraud. Reasoning refers to remarks even though the "
        "remarks list is empty. Correct policy fields do not cure these defects.",
    ),
    "case_5": (
        "Correct within scope",
        "All repeats preserve unknown reason/validity, request the "
        "reason, and use Possibly covered / Manual review. The conditional phrase about "
        "absence of a valid reason is a hypothetical policy condition, not an established "
        "invalidity finding. The brief allows Manual or Rejection review; this project "
        "deliberately uses Manual until validity is assessed.",
    ),
    "standard": (
        "Correct fields; wording concern",
        "All repeats match extraction and the complete "
        "Standard path with High/3. The confidence rationale says no documentation "
        "verification is required; that overstates what submitted synthetic inventory "
        "establishes. Human review and document authenticity checks remain necessary; "
        "metadata human_review_required is True. Standard routing is no final approval.",
    ),
}


def read(path):
    return json.loads((ROOT / path).read_text())


def digest(path):
    return hashlib.sha256((ROOT / path).read_bytes()).hexdigest()


def require(condition, message):
    if not condition:
        raise ValueError(message)


def measurements(rows):
    times = sorted(row["latency_ms"] / 1000 for row in rows)
    known = [row["usage"] for row in rows if row.get("usage") is not None]
    return {
        "runs": len(rows),
        "completed": sum(r["score"]["completed"] for r in rows),
        "degraded": sum(r["processing_status"] == "degraded" for r in rows),
        "policy_pass": sum(r["score"]["core_pass"] for r in rows),
        "extraction_match": sum(r["score"]["extraction_exact_match"] for r in rows),
        "targeted_pass": sum(r["score"]["targeted_pass"] for r in rows),
        "generation_requests": sum(r["generation_requests"] for r in rows),
        "correction_slots": sum(r["corrections"] for r in rows),
        "usage_known_runs": len(known),
        "known_token_subtotals": {
            key: sum(u[key] for u in known)
            for key in ("input_tokens", "output_tokens", "total_tokens")
        },
        "latency_seconds": {
            "minimum": min(times),
            "median": statistics.median(times),
            "p95_nearest_rank": times[math.ceil(0.95 * len(times)) - 1],
            "maximum": max(times),
            "sum": sum(times),
        },
    }


def missing_quality(rows, runs, targets, documents_only=False):
    tp = fp = fn = 0
    for row in rows:
        expected = set(targets[row["case_id"]]["missing"])
        actual = {f["code"] for f in runs[row["run_file"]]["policy_result"]["missing_information"]}
        if documents_only:
            expected &= DOCUMENT_CODES
            actual &= DOCUMENT_CODES
        tp += len(expected & actual)
        fp += len(actual - expected)
        fn += len(expected - actual)
    return {
        "true_positive": tp,
        "false_positive": fp,
        "false_negative": fn,
        "precision": tp / (tp + fp) if tp + fp else None,
        "recall": tp / (tp + fn) if tp + fn else None,
    }


def load_run_snapshots(rows):
    runs, inputs = {}, {}
    for row in rows:
        path = CANDIDATE.parent / row["run_file"]
        run = read(path)
        LLMRun.model_validate(run)
        claim = ClaimInput.model_validate(read(CANDIDATE.parent / row["input_file"]))
        canonical = hashlib.sha256(claim.model_dump_json().encode()).hexdigest()
        require(
            canonical == row["canonical_input_sha256"] == run["input_sha256"],
            f"Input mismatch: {path}",
        )
        meta = run["output"]["metadata"]
        require(
            meta["usage"] == row["usage"] and meta["latency_ms"] == row["latency_ms"],
            f"Measurement mismatch: {path}",
        )
        require(meta["provider"] == "ollama", f"Nonlocal provider: {path}")
        runs[row["run_file"]] = run
        inputs[row["input_file"]] = claim.model_dump(mode="json")
    return runs, inputs


def phase_measurements(runs, workflow_totals):
    phases = {}
    for phase in ("interpret", "explain"):
        traces = [c for run in runs.values() for c in run["calls"] if c["stage"] == phase]
        sent = [c for c in traces if c["request_attempted"]]
        phases[phase] = {
            "trace_entries": len(traces),
            "generation_requests": len(sent),
            "corrections_attempted": sum(c["kind"] == "correction" for c in sent),
            "unsent_corrections": sum(not c["request_attempted"] for c in traces),
            "request_latency_seconds_median": statistics.median(
                c["elapsed_ms"] / 1000 for c in sent
            ),
            "known_token_subtotals": {
                key: sum(c["usage"][key] for c in sent if c["usage"])
                for key in ("input_tokens", "output_tokens", "total_tokens")
            },
        }
    require(
        sum(p["generation_requests"] for p in phases.values())
        == workflow_totals["generation_requests"],
        "Phase/workflow generation counts differ",
    )
    for token_key in ("input_tokens", "output_tokens", "total_tokens"):
        require(
            sum(p["known_token_subtotals"][token_key] for p in phases.values())
            == workflow_totals["known_token_subtotals"][token_key],
            "Phase/workflow token counts differ",
        )
    return phases


def collect(*, verify_source=False):
    candidate, baseline = read(CANDIDATE), read(BASELINE)
    require(candidate["processing_status"] == "completed", "Incomplete candidate batch")
    comparison = read(Path("reports/evaluation/comparison.json"))
    manifest = {a["path"]: a["sha256"] for a in comparison["artifacts"]}
    for path, sha in manifest.items():
        require(digest(Path(path)) == sha, f"Changed frozen artifact: {path}")
    if verify_source:
        for key in ("source_sha256", "evaluator_sha256"):
            for path, sha in candidate[key].items():
                require(digest(Path(path)) == sha, f"Changed candidate source: {path}")
    rows = candidate["rows"]
    baseline_inputs = {
        (r["case_id"], r["repeat"]): r["canonical_input_sha256"] for r in baseline["rows"]
    }
    require(
        all(
            baseline_inputs[(r["case_id"], r["repeat"])] == r["canonical_input_sha256"]
            for r in rows
            if r["cohort"] == "core"
        ),
        "Baseline/candidate core inputs differ",
    )
    runs, inputs = load_run_snapshots(rows)
    cohorts = {
        "baseline_core": measurements(baseline["rows"]),
        "candidate_core": measurements([r for r in rows if r["cohort"] == "core"]),
        "candidate_challenges": measurements([r for r in rows if r["cohort"] == "challenge"]),
        "candidate_all": measurements(rows),
    }
    require(
        cohorts["candidate_all"]["policy_pass"] == candidate["aggregate"]["core_pass"],
        "Aggregate policy mismatch",
    )
    targets = {c["id"]: c["target"] for c in candidate["cases"]}
    per_case = {name: measurements([r for r in rows if r["case_id"] == name]) for name in targets}
    phases = phase_measurements(runs, cohorts["candidate_all"])
    representatives = []
    for name in CORE:
        row = next(r for r in rows if r["case_id"] == name and r["repeat"] == 1)
        representatives.append(
            {
                "case_id": name,
                "repeat": 1,
                "expected": targets[name],
                "assessment": dict(zip(("judgment", "rationale"), ASSESSMENTS[name], strict=True)),
                "row": row,
                "actual_input": inputs[row["input_file"]],
                "actual_output": runs[row["run_file"]]["output"],
            }
        )
    evidence_paths = [
        BASELINE,
        CANDIDATE,
        Path("reports/evaluation/comparison.json"),
        Path("reports/evaluation/prose_review.json"),
        Path("reports/evaluation/faults_aa3479ae.json"),
        Path("reports/evaluation/current_controlled_failures.json"),
        Path("reports/evaluation/controlled_failures.json"),
        Path("reports/evaluation/verification.json"),
    ]
    evidence_paths += [
        CANDIDATE.parent / row[k] for row in rows for k in ("input_file", "run_file", "drafts_file")
    ]
    return {
        "artifact_kind": "saved_evidence_results_report",
        "report_date": "2026-12-02",
        "actual_inference_during_reporting": False,
        "baseline": str(BASELINE),
        "candidate": str(CANDIDATE),
        "model": candidate["model"],
        "settings": candidate["settings"],
        "cohorts": cohorts,
        "per_case": per_case,
        "phases": phases,
        "missing_information_quality": missing_quality(rows, runs, targets),
        "document_and_contact_quality": missing_quality(rows, runs, targets, True),
        "confidence_distribution": dict(Counter(r["confidence"] for r in rows)),
        "all_outputs_human_review_required": all(
            run["output"]["metadata"]["human_review_required"] for run in runs.values()
        ),
        "candidate_assessment_scope": "Assistant review, not independent claim-officer signoff. "
        "All 18 core final summaries/reasoning/confidence texts reviewed; all 29 first-repeat "
        "final reasoning/confidence texts also covered by step-10 prose review. "
        "Rejected drafts are not final outputs.",
        "cost": {
            "scope": "Selected 41-run local candidate batch only; not lifetime project cost",
            "local_api_fee_usd": 0,
            "paid_provider_requests": 0,
            "basis": "Recorded Ollama loopback inference; no paid API token tariff applies. "
            "No account invoice or power meter was inspected.",
            "energy_kwh": None,
            "electricity_cost": None,
            "hardware_amortization": None,
            "labor_cost": None,
            "total_operating_cost": None,
        },
        "representatives": representatives,
        "rows": rows,
        "evidence_sha256": {str(p): digest(p) for p in evidence_paths},
    }


def table(headers, rows):
    return "\n".join(
        ["| " + " | ".join(headers) + " |", "|" + "|".join("---" for _ in headers) + "|"]
        + ["| " + " | ".join(str(c).replace("|", "\\|") for c in row) + " |" for row in rows]
    )


def link(path, label):
    return f"[{label}]({Path(path).relative_to('reports').as_posix()})"


SCORE_DIMENSIONS = ("Grounding", "Policy", "Completeness", "Consistency", "Confidence", "Clarity")
SCORECARD_METRICS = ("policy_pass", "extraction_match", "completed", "targeted_pass")


@dataclass(frozen=True)
class ReviewedCase:
    case_id: str
    title: str
    counts: dict
    scores: dict
    total_score: int
    fallback: bool
    finding: str
    deductions: str


def calculate_scorecard(data, review):
    """Validate the retrospective review and aggregate only the five supplied cases."""
    supplied_cases = CORE[:-1]
    require(review["batch"] == data["candidate"], "Review references another batch")
    require(
        set(review["cases"]) == set(supplied_cases), "Review must cover the five supplied cases"
    )
    cases = []
    for case in supplied_cases:
        entry = review["cases"][case]
        counts = data["per_case"][case]
        scores = entry["scores"]
        require(set(scores) == set(SCORE_DIMENSIONS), f"Unexpected rubric dimensions: {case}")
        require(all(type(v) is int and 0 <= v <= 2 for v in scores.values()), f"Bad score: {case}")
        require(counts["runs"] == 3, f"Unexpected repeat count: {case}")
        fallback = counts["degraded"] == counts["runs"]
        require(
            entry["assessment"] == ("fallback" if fallback else "completed"),
            f"Review status mismatch: {case}",
        )
        cases.append(
            ReviewedCase(
                case_id=case,
                title=entry["title"],
                counts=counts,
                scores=scores,
                total_score=sum(scores.values()),
                fallback=fallback,
                finding=entry["finding"],
                deductions=entry["deductions"],
            )
        )
    totals = {key: sum(case.counts[key] for case in cases) for key in ("runs", *SCORECARD_METRICS)}
    return cases, totals


def render_scorecard(data):
    cases, totals = calculate_scorecard(data, read(REVIEW / "scorecard.json"))
    summary_rows, dimension_rows = [], []
    for number, case in enumerate(cases, 1):
        results = " | ".join(
            f"{case.counts[key]}/{case.counts['runs']}" for key in SCORECARD_METRICS
        )
        score = f"{case.total_score}/12" + (" for the fallback" if case.fallback else "")
        summary_rows.append(
            f"| [{number} · {case.title}](#{case.case_id}) | {results} | {score} | {case.finding} |"
        )
        values = " | ".join(str(case.scores[d]) for d in SCORE_DIMENSIONS)
        dimension_rows.append(f"| {number} | {values} | {case.deductions} |")
    total_cells = " | ".join(f"**{totals[key]}/{totals['runs']}**" for key in SCORECARD_METRICS)
    summary_rows.append(f"| **Five supplied cases** | {total_cells} | | |")
    return (
        (ROOT / REVIEW / "scorecard.md")
        .read_text()
        .rstrip()
        .format(summary_rows="\n".join(summary_rows), dimension_rows="\n".join(dimension_rows))
    )


def render_introduction(data):
    return [
        "# Claim triage results report",
        "",
        "Prepared 2 December 2026 from saved actual runs.",
        "",
        "The final local batch has **41/41 matching core policy results**, **33/41 exact "
        "narrative extractions**, **35 completed / 6 degraded assessments**, and **27/41 combined "
        "targeted passes**. All six core routes remain unchanged across three repeats. These "
        "are development-suite results; they do not establish production accuracy "
        "or correct prose.",
        "",
        "## Evidence and method",
        "",
        f"Primary batch: {link(CANDIDATE, 'final frozen report')}. "
        f"Comparison: {link(BASELINE, 'baseline report')}. "
        "[Machine-readable report](test_results.json) contains full representative inputs/outputs, "
        "unrounded measurements, all 41 row records and evidence SHA-256 hashes.",
        "",
        "Five supplied scenarios plus one complete Standard path were each run three times "
        "(18 core workflows); 23 challenges ran once each. Repeat 1 is shown consistently below, "
        "including failures. Golden expectations were kept out of runtime prompts. All data is "
        "synthetic; completed backgrounds and original provenance are retained in each input. "
        "The interpreter receives narrative/document descriptions only; structured fields feed "
        "the Python policy engine independently. A correct route can therefore coexist with "
        "incorrect extraction. Rejected drafts remain diagnostics, never substituted "
        "for final text.",
        "",
        "Core policy match requires the documented route, allowed coverage, exact missing-item "
        "codes, risk codes and remarks. Combined targeted pass additionally requires exact event "
        "and observation extraction and completed status. Neither score checks every sentence. "
        "Confidence is ordinal AI assessment confidence (High/3, Medium/2, Low/1), "
        "not probability; "
        "degraded Low/1 is an application fallback. No calibration experiment was performed.",
        "",
        "### Runtime identity",
        "",
        "```json",
        json.dumps({"model": data["model"], "settings": data["settings"]}, indent=2),
        "```",
        "",
        "Recorded prompts: interpret_ollama_v7 and explain_v7; reliability 3.1.0; "
        "application_checked_sources_v2. Full prompt, source, evaluator and effective-policy "
        "fingerprints are preserved in the primary batch and run records. Threshold overrides "
        "are recorded per row; default is three prior claims in 12 calendar months, excluding "
        "current claim. Local generation uses temperature zero and thinking disabled.",
    ]


def render_aggregate_outcomes(data):
    return [
        "## Aggregate outcomes",
        "",
        table(
            ["Cohort", "Runs", "Completed", "Degraded", "Policy", "Extraction", "Combined"],
            [
                [name]
                + [
                    m[k]
                    for k in (
                        "runs",
                        "completed",
                        "degraded",
                        "policy_pass",
                        "extraction_match",
                        "targeted_pass",
                    )
                ]
                for name, m in data["cohorts"].items()
            ],
        ),
        "",
        "Only baseline_core versus candidate_core is an equal-size cohort comparison. "
        "Core combined passes increased from 3/18 to 9/18 and completed assessments from 12/18 "
        "to 15/18; core policy fields remained 18/18. Prompts were tuned using these cases, so "
        "this is not held-out generalization. Temperature-zero repeats are not independent "
        "samples. The earlier 40/41-scoring candidate remains archived; review found prose "
        "defects, so its higher score was not selected as the final result. An aborted "
        "source-changed batch and all intermediate candidates are excluded from these totals.",
        "",
        table(
            ["Missing-set scope (41 runs)", "TP", "FP", "FN", "Precision", "Recall"],
            [
                [label]
                + [
                    q[k]
                    for k in (
                        "true_positive",
                        "false_positive",
                        "false_negative",
                        "precision",
                        "recall",
                    )
                ]
                for label, q in [
                    ("All required items", data["missing_information_quality"]),
                    ("Documents, evidence and contact", data["document_and_contact_quality"]),
                ]
            ],
        ),
        "",
        "Precision = TP/(TP+FP); recall = TP/(TP+FN), micro-aggregated over expected item "
        "codes per workflow, including repeat occurrences. The document/contact subset excludes "
        "late reasons, history, event/geography/timing clarifications. Counts assess application "
        "checklist behavior on supplied metadata; no image, PDF authenticity or OCR was evaluated.",
    ]


def render_latency_and_cost(data):
    candidate = data["cohorts"]["candidate_all"]
    return [
        "## Latency, usage and cost",
        "",
        table(
            [
                "Cohort",
                "Min s",
                "Median s",
                "p95 s",
                "Max s",
                "Requests",
                "Input tokens",
                "Output tokens",
                "Total tokens",
            ],
            [
                [name]
                + [
                    f"{m['latency_seconds'][k]:.3f}"
                    for k in ("minimum", "median", "p95_nearest_rank", "maximum")
                ]
                + [m["generation_requests"]]
                + [
                    m["known_token_subtotals"][k]
                    for k in ("input_tokens", "output_tokens", "total_tokens")
                ]
                for name, m in data["cohorts"].items()
            ],
        ),
        "",
        f"All {candidate['usage_known_runs']}/41 candidate workflows have reported usage. "
        f"Summed pipeline time is {candidate['latency_seconds']['sum']:.3f} seconds, "
        "including correction work. It is not total project effort, batch elapsed time "
        "or energy consumption. Timing is measured by the client around the triage pipeline; "
        "runtime inventory, export "
        "and UI interaction are excluded. Per-request time includes local request/validation "
        "overhead, not just model compute. Cache, warmup, device load and hardware were not "
        "controlled; no production speed or cross-provider claim follows. p95 uses nearest rank "
        "(ceil(0.95*n)); three-repeat core p95 is simply its maximum.",
        "",
        table(
            [
                "Phase",
                "Sent requests",
                "Sent corrections",
                "Unsent corrections",
                "Request median s",
                "Input tokens",
                "Output tokens",
            ],
            [
                [
                    name,
                    m["generation_requests"],
                    m["corrections_attempted"],
                    m["unsent_corrections"],
                    f"{m['request_latency_seconds_median']:.3f}",
                    m["known_token_subtotals"]["input_tokens"],
                    m["known_token_subtotals"]["output_tokens"],
                ]
                for name, m in data["phases"].items()
            ],
        ),
        "",
        "There are 101 trace entries: 100 generation attempts and one correction blocked "
        "before sending by the conservative context guard. Nineteen correction slots were used; "
        "18 sent a request. Token totals include rejected generated responses and repeated prompt "
        "context, not only final text. Native Ollama prompt/evaluation counts are not OpenAI "
        "billable tokens. These are client-attempt counts, not proof of server acceptance in "
        "arbitrary network failures. Unknown usage in failure records remains null, never zero.",
        "",
        table(
            ["Cost measure", "Result", "Basis / limit"],
            [
                [
                    "Local API fee, selected 41 runs",
                    "USD 0",
                    "Ollama loopback; no paid provider calls",
                ],
                [
                    "New generation for this report",
                    "0 requests",
                    "Offline saved-evidence processing",
                ],
                ["Electricity / energy", "Not measured", "No power meter or tariff collected"],
                ["Hardware amortization / labor", "Not measured", "No allocation or time study"],
                [
                    "Total operating or lifetime project cost",
                    "Unknown",
                    "Must not be reported as zero",
                ],
            ],
        ),
        "",
        "Zero API fees follow from the recorded local provider path; no account invoice was "
        "inspected. No paid model calls were made to prepare this report. Earlier development, "
        "CLI/UI and historical integration runs are separate evidence, not part of the 281,207 "
        "candidate-token total. No hypothetical cloud-price conversion is presented.",
    ]


def render_case_details(rep, metrics):
    name, row, out = rep["case_id"], rep["row"], rep["actual_output"]
    latency = metrics["latency_seconds"]
    input_excerpt = {
        key: value for key, value in rep["actual_input"].items() if key in INPUT_EXCERPT_FIELDS
    }
    return [
        f"### {name}",
        "",
        f"**Assessment: {rep['assessment']['judgment']}.** {rep['assessment']['rationale']}",
        "",
        "Expected policy target (separate from actual):",
        "",
        "```json",
        json.dumps(rep["expected"], indent=2),
        "```",
        "",
        f"Actual repeat 1: **{row['processing_status']}**, {row['latency_ms'] / 1000:.3f} s, "
        f"{row['generation_requests']} generation attempts, "
        f"{row['usage']['total_tokens']:,} total tokens. "
        f"Across three repeats: {metrics['completed']}/3 completed, "
        f"{metrics['policy_pass']}/3 policy, "
        f"{metrics['extraction_match']}/3 extraction, {metrics['targeted_pass']}/3 combined. "
        f"Latency min/median/max {latency['minimum']:.3f}/"
        f"{latency['median']:.3f}/{latency['maximum']:.3f} s.",
        "",
        "Actual input excerpt:",
        "",
        "```json",
        json.dumps(input_excerpt, indent=2),
        "```",
        "",
        "Actual final assessment (unchanged):",
        "",
        "```json",
        json.dumps({k: v for k, v in out.items() if k != "metadata"}, indent=2),
        "```",
        "",
        "All repeat evidence: "
        + "; ".join(
            f"{i}: "
            + link(CANDIDATE.parent / f"{name}_repeat_{i}.input.json", "full input")
            + " / "
            + link(CANDIDATE.parent / f"{name}_repeat_{i}.run.json", "full run + output")
            + " / "
            + link(CANDIDATE.parent / f"{name}_repeat_{i}.check.json", "checks")
            for i in (1, 2, 3)
        )
        + ".",
    ]


def render_case_results(data):
    lines = [
        "## Actual supplied-case and Standard-path results",
        "",
        table(
            ["Case", "Repeat-1 status", "Coverage", "Route", "Confidence", "Assessment"],
            [
                [
                    r["case_id"],
                    r["row"]["processing_status"],
                    r["actual_output"]["initial_coverage_assessment"],
                    r["actual_output"]["recommended_routing"],
                    f"{r['actual_output']['confidence_level']}/{r['actual_output']['confidence_score']}",
                    r["assessment"]["judgment"],
                ]
                for r in data["representatives"]
            ],
        ),
        "",
        data["candidate_assessment_scope"],
        "",
        "The JSON blocks show exact saved input fields (an excerpt, omitting provenance and "
        "other background fields) and all final assessment fields (metadata linked in the full "
        "run). Seven mandatory headings are represented by summary, coverage, missing items, "
        "risk flags, routing, reasoning and confidence; score/rationale and remarks supplement "
        "those headings. Full unabridged inputs and outputs also appear in test_results.json.",
    ]
    for rep in data["representatives"]:
        lines.append("")
        lines.extend(render_case_details(rep, data["per_case"][rep["case_id"]]))
    return lines


def render_challenges(data):
    return [
        "## Challenge and failure outcomes",
        "",
        "Each challenge ran once; no repeated-stability claim is made. Policy checks match "
        "23/23, extraction 21/23, completed 20/23 and combined 18/23. Original checkpoint issues "
        "are resolved in story_conflict and filing_31; their final evidence is retained below.",
        "",
        table(
            [
                "Challenge / input + final run",
                "Status",
                "Route",
                "Extraction",
                "Combined",
                "Latency s",
                "Tokens",
            ],
            [
                [
                    link(CANDIDATE.parent / r["input_file"], r["case_id"])
                    + " / "
                    + link(CANDIDATE.parent / r["run_file"], "run"),
                    r["processing_status"],
                    r["route"],
                    r["score"]["extraction_exact_match"],
                    r["score"]["targeted_pass"],
                    f"{r['latency_ms'] / 1000:.3f}",
                    r["usage"]["total_tokens"],
                ]
                for r in data["rows"]
                if r["cohort"] == "challenge"
            ],
        ),
        "",
        "[Simulated faults](evaluation/faults_aa3479ae.json): 60/60 (20 injected structured "
        "provider faults, three repeats), zero HTTP/inference. Synthetic tokens/timings are "
        "excluded from real-model usage, latency and cost. [Final-source connector checks]"
        "(evaluation/current_controlled_failures.json): 4/4, comprising unavailable runtime "
        "three times and an unsent context rejection once, each with zero generation and "
        "explicit degraded exit 5. The [earlier connector series]"
        "(evaluation/controlled_failures.json) also includes missing-model hard exit 3; it is "
        "historical, not a new final-source generation. [Step-10 software verification]"
        "(evaluation/verification.json) records 364 offline tests and package checks. These "
        "denominators measure different things and must not be added to the 41 model workflows.",
    ]


def render_limitations():
    return [
        "## Limitations, residual findings and next improvements",
        "",
        "1. **Extraction and evidence.** Case 1 omits third-party involvement; case 4 and "
        "independent_fraud_override infer an unstated cause; explicit_denial omits a racing "
        "denial. Improve recall and cause precision on a broader independent corpus. Exact "
        "quotes/pointers establish provenance, not semantic entailment. Submitted-document "
        "descriptions are declarations; no actual photos, reports, OCR or fraud detection ran.",
        "2. **Accepted prose can still be wrong.** Case 4 refers to nonexistent remarks; "
        "unknown_geography calls two unknown assessments a disagreement; outside_geography "
        "adds unwarranted geographic uncertainty; late_reason_invalid adds uncertainty despite "
        "a supplied invalidity assessment. Standard-path wording can imply document verification "
        "is unnecessary. Targeted-passing outputs can therefore remain risky. Improve semantic "
        "validation and test these examples before changing any scoring claim.",
        "3. **Conservative rejection has a usability cost.** Case 2 (three times), "
        "history_cutoff_in and leap_window exhaust conflict wording checks; delay_conflict "
        "rejects a validity assertion and blocks its oversized correction before sending. "
        "Safe Low/1 fallbacks preserve referral, but six workflows are not AI completions. "
        "Negation checks use limited English cues; byte-based context estimates may reject "
        "inputs that fit. Improve these with verified tokenization and broader language tests.",
        "4. **Small, tuned benchmark.** Twenty-nine unique synthetic inputs, three core repeats "
        "and no independent officer or held-out production set cannot support a production "
        "accuracy, fairness, calibration, multilingual or adversarial-security claim. No "
        "exhaustive sentence-by-sentence truth proof was performed. The UI/CLI integration "
        "checks establish operation, not independent semantic accuracy.",
        "5. **Human authority and scope.** All 41 outputs retain human_review_required=True; "
        "neither Standard processing nor Rejection/Fraud review is a final insurance action. "
        "No payment, denial or external notification is performed. Repeated-claims threshold "
        "three is a configurable user-agreed heuristic, not an actuarially validated fraud rule. "
        "Policy interpretations (including police-report equivalence and theft-photo waiver) "
        "belong to this prototype and require business validation before deployment.",
        "6. **Measurement limits.** Local usage is reported by Ollama; no independent tokenizer, "
        "energy, invoice, hardware allocation or labor measurement was collected. Request "
        "attempts, pipeline latency and API fees cannot establish total operating cost.",
        "",
        "Step-10 [prose review](evaluation/prose_review.json) retains the earlier detailed "
        "findings. The report adds review of all 18 core final texts, including the Standard "
        "verification wording concern; it makes no claim of independent human officer review. "
        "Improve extraction, prose validation and context accounting, then rerun the full suite "
        "and review new outputs. Preserve historical failures and do not silently rewrite them.",
    ]


def render_reproduction():
    return [
        "## Reproduce this report without model calls",
        "",
        "```bash",
        ".venv/bin/python evaluation/build_results_report.py --check",
        "```",
        "",
        "Omit --check to rebuild reports/test_results.md and reports/test_results.json from the "
        "selected saved evidence. The command checks frozen source/evaluator/artifact hashes, "
        "validates all candidate runs and canonical input hashes, and never creates a provider "
        "or opens a network connection. It fails if evidence or selected source has changed. "
        "Generated JSON preserves full-precision figures; displayed times are rounded. "
        "New source/model evaluation belongs in a new batch, not a rewrite of old evidence.",
    ]


def render(data):
    sections = [
        render_introduction(data),
        render_aggregate_outcomes(data),
        [render_scorecard(data)],
        render_latency_and_cost(data),
        render_case_results(data),
        render_challenges(data),
        render_limitations(),
        render_reproduction(),
        [(ROOT / REVIEW / "rubric.md").read_text()],
    ]
    return "\n\n".join("\n".join(section) for section in sections)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Verify reports without writing")
    parser.add_argument(
        "--verify-source",
        action="store_true",
        help="Also require the working source to match the December 2 checkout",
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=ROOT / "reports",
        help="Directory for both generated reports (default: reports)",
    )
    args = parser.parse_args()
    data = collect(verify_source=args.verify_source)
    historical_json = json.dumps(data, indent=2) + "\n"
    require(
        hashlib.sha256(historical_json.encode()).hexdigest() == HISTORICAL_JSON_SHA256,
        "Rebuilt December 2 evidence differs from the archived report",
    )
    outputs = {
        args.output_dir / "test_results.json": historical_json,
        args.output_dir / "test_results.md": render(data),
    }
    if not args.check:
        args.output_dir.mkdir(parents=True, exist_ok=True)
    for path, contents in outputs.items():
        if args.check:
            require(
                path.is_file() and path.read_text() == contents, f"Stale results report: {path}"
            )
        else:
            path.write_text(contents)
    print("Results report verified" if args.check else "Results report written (offline)")


if __name__ == "__main__":
    main()
