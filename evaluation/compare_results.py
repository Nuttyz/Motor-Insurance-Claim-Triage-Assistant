"""Summarize saved evaluation batches without generating model output."""

import argparse
import hashlib
import json
from pathlib import Path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--baseline", type=Path, required=True)
    parser.add_argument("--candidate", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, default=Path("reports/evaluation"))
    args = parser.parse_args()
    base = json.loads(args.baseline.read_text())
    candidate = json.loads(args.candidate.read_text())
    assert candidate["processing_status"] == "completed"
    rows = candidate["rows"]
    core = [r for r in rows if r["cohort"] == "core"]
    checks = {}
    for label, items in [
        ("baseline_core", base["rows"]),
        ("candidate_core", core),
        ("candidate_all", rows),
    ]:
        checks[label] = {
            "runs": len(items),
            "completed": sum(r["score"]["completed"] for r in items),
            "policy_pass": sum(r["score"]["core_pass"] for r in items),
            "extraction_match": sum(r["score"]["extraction_exact_match"] for r in items),
            "targeted_pass": sum(r["score"]["targeted_pass"] for r in items),
        }
    artifacts = []
    for folder in [args.baseline.parent, args.candidate.parent]:
        for path in sorted(folder.glob("*.json")):
            artifacts.append(
                {"path": str(path), "sha256": hashlib.sha256(path.read_bytes()).hexdigest()}
            )
    report = {
        "artifact_kind": "evaluation_comparison",
        "baseline": str(args.baseline),
        "candidate": str(args.candidate),
        "counts": checks,
        "candidate_aggregate": candidate["aggregate"],
        "artifacts": artifacts,
        "limitations": [
            (
                "Development data was used for prompt tuning; no held-out or production "
                "accuracy claim."
            ),
            "Three temperature-zero repeats are not independent random samples.",
            "Targeted checks do not prove all prose; see prose_review.json.",
            "Simulated faults are separate from actual model inference; unknown usage is not zero.",
        ],
    }
    args.output_dir.mkdir(parents=True, exist_ok=True)
    (args.output_dir / "comparison.json").write_text(json.dumps(report, indent=2) + "\n")
    lines = [
        "# Step 10 evaluation summary",
        "",
        f"Baseline: `{args.baseline}`",
        f"Candidate: `{args.candidate}`",
        "",
        "| Cohort | Runs | Completed | Policy | Extraction | Targeted |",
        "|---|---:|---:|---:|---:|---:|",
    ]
    for label, item in checks.items():
        lines.append("| " + label + " | " + " | ".join(str(v) for v in item.values()) + " |")
    lines += [
        "",
        (
            "Core means five supplied scenarios plus a complete Standard path, each "
            "repeated three times."
        ),
        (
            "The candidate also exercises 23 challenges once each; challenge runs do not"
            " establish repeated stability."
        ),
        "",
        "| Case | Runs | Completed | Targeted | Routes |",
        "|---|---:|---:|---:|---|",
    ]
    for name, item in candidate["aggregate"]["per_case"].items():
        lines.append(
            f"| {name} | {item['runs']} | {item['completed']} | "
            f"{item['targeted_pass']} | {', '.join(item['routes'])} |"
        )
    lines += [
        "",
        "## Interpretation",
        "",
        (
            "The original baseline and failed candidates remain archived. Changes "
            "isolate narrative extraction from structured defaults, distinguish explicit"
            " denial from absence, constrain nullable event evidence, provide concrete "
            "uncertainty context, preserve application-owned route/score formatting, and"
            " clarify unknown geography."
        ),
        (
            "Unknown inventory is not known absence; a missing late reason is not an "
            "invalid reason. Conflicting causes must remain unresolved rather than "
            "selecting one account."
        ),
        (
            "See prose_review.json for assistant review and remaining caveats. Human "
            "claim officers retain final decisions."
        ),
        "",
        "## Limits",
        "",
        *["- " + v for v in report["limitations"]],
    ]
    (args.output_dir / "summary.md").write_text("\n".join(lines) + "\n")
    print(json.dumps(checks))


if __name__ == "__main__":
    main()
