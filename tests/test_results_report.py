"""Reporting must preserve evidence and distinguish missing measurements from zero."""

import hashlib
import importlib
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).parents[1]


@pytest.fixture
def report_builder(monkeypatch):
    monkeypatch.syspath_prepend(str(ROOT / "evaluation"))
    return importlib.import_module("build_results_report")


def measurement_row(milliseconds, usage):
    return {
        "latency_ms": milliseconds,
        "usage": usage,
        "score": {
            "completed": True,
            "core_pass": True,
            "extraction_exact_match": True,
            "targeted_pass": True,
        },
        "processing_status": "completed",
        "generation_requests": 2,
        "corrections": 0,
    }


def test_partial_usage_is_a_known_subtotal_not_complete_zero(report_builder):
    rows = [
        measurement_row(1000, None),
        measurement_row(3000, {"input_tokens": 8, "output_tokens": 2, "total_tokens": 10}),
    ]
    result = report_builder.measurements(rows)
    assert result["runs"] == 2 and result["usage_known_runs"] == 1
    assert result["known_token_subtotals"]["total_tokens"] == 10
    assert result["latency_seconds"] == {
        "minimum": 1,
        "median": 2,
        "p95_nearest_rank": 3,
        "maximum": 3,
        "sum": 4,
    }


def test_missing_item_quality_counts_errors_and_scopes_documents(report_builder):
    rows = [{"case_id": "example", "run_file": "run"}]
    runs = {
        "run": {
            "policy_result": {
                "missing_information": [
                    {"code": "claim_form"},
                    {"code": "claim_form"},
                    {"code": "event_type"},
                ]
            }
        }
    }
    targets = {"example": {"missing": ["claim_form", "police_report"]}}
    all_items = report_builder.missing_quality(rows, runs, targets)
    documents = report_builder.missing_quality(rows, runs, targets, True)
    assert all_items == {
        "true_positive": 1,
        "false_positive": 1,
        "false_negative": 1,
        "precision": 0.5,
        "recall": 0.5,
    }
    assert documents == {
        "true_positive": 1,
        "false_positive": 0,
        "false_negative": 1,
        "precision": 1,
        "recall": 0.5,
    }


def test_empty_expected_and_actual_sets_have_no_invented_percentage(report_builder):
    result = report_builder.missing_quality([], {}, {})
    assert result["precision"] is None and result["recall"] is None


def test_changed_evidence_blocks_report_generation(report_builder, monkeypatch):
    real_digest = report_builder.digest
    monkeypatch.setattr(
        report_builder,
        "digest",
        lambda path: "changed" if path == report_builder.CANDIDATE else real_digest(path),
    )
    with pytest.raises(ValueError, match="Changed frozen artifact"):
        report_builder.collect()


def test_clean_rebuild_preserves_history_and_checks_review(report_builder, monkeypatch, tmp_path):
    args = ["build_results_report.py", "--output-dir", str(tmp_path)]
    monkeypatch.setattr(sys, "argv", args)
    report_builder.main()
    monkeypatch.setattr(sys, "argv", [*args, "--check"])
    report_builder.main()

    path = tmp_path / "test_results.md"
    contents = path.read_bytes()
    start = contents.index(b"## Retrospective rubric review")
    end = contents.index(b"## Latency, usage", start)
    appendix = contents.index(b"\n## Appendix: Retrospective output-quality rubric")
    historical = contents[:start] + contents[end:appendix]
    assert hashlib.sha256(historical).hexdigest() == (
        "35b437451515e3cc337555c7d0dfd60d32f77f756d26a14fcedc5720da8ba5c7"
    )
    assert b"**15/15** | **9/15** | **12/15** | **6/15**" in contents[start:end]
    assert contents.count(b"10/12 for the fallback") == 1
    path.write_bytes(contents.replace(b"10/12 for the fallback", b"11/12 for the fallback"))
    with pytest.raises(ValueError, match="Stale results report"):
        report_builder.main()
