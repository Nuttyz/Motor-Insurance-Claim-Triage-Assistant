"""Repeat controlled injected-provider faults. No HTTP or actual model generation."""

import argparse
import asyncio
import json
from datetime import UTC, datetime, timedelta
from pathlib import Path
from uuid import uuid4

from suite import ROOT, source_hashes

from claim_triage.config import Settings
from claim_triage.fixtures import load_claim_case
from claim_triage.llm_contracts import InterpretationDraft, WritingDraft
from claim_triage.provider import ProviderError, ProviderReply
from claim_triage.schemas import ClaimInput, TokenUsage
from claim_triage.service import LLMIntegrationError, triage_claim

FAULTS = {
    "transient_then_success": ({"interpret": ["transient", "good"]}, "standard", "completed", 3),
    "bad_quote_corrected": ({"interpret": ["bad_quote", "good"]}, "standard", "completed", 3),
    "malformed_corrected": ({"interpret": ["malformed", "good"]}, "standard", "completed", 3),
    "four_attempts": (
        {"interpret": ["bad_quote", "good"], "explain": ["transient", "good"]},
        "standard",
        "completed",
        4,
    ),
    "retry_consumes_slot": ({"interpret": ["transient", "bad_quote"]}, "standard", "degraded", 2),
    "correction_consumes_slot": (
        {"interpret": ["bad_quote", "transient"]},
        "standard",
        "degraded",
        2,
    ),
    "exhausted_interpretation": (
        {"interpret": ["transient", "transient"]},
        "standard",
        "degraded",
        2,
    ),
    "refusal": ({"interpret": ["refusal"]}, "standard", "degraded", 1),
    "incomplete": ({"interpret": ["incomplete"]}, "standard", "degraded", 1),
    "unsent_context": ({"interpret": ["context"]}, "standard", "degraded", 1),
    "wrong_route": ({"explain": ["wrong_route", "wrong_route"]}, "standard", "degraded", 3),
    "approval_injection": ({"explain": ["approval", "approval"]}, "standard", "degraded", 3),
    "preserve_rejection": ({"explain": ["refusal"]}, "rejection", "degraded", 2),
    "preserve_fraud": ({"explain": ["refusal"]}, "fraud", "degraded", 2),
    "document_confidence_corrected": ({"explain": ["low", "good"]}, "missing", "completed", 3),
    "uncertain_high": ({"explain": ["high", "high"]}, "late", "degraded", 3),
    "auth_hard": ({"interpret": ["authentication_failed"]}, "standard", "hard_error", 1),
    "permission_hard": ({"interpret": ["permission_denied"]}, "standard", "hard_error", 1),
    "quota_hard": ({"interpret": ["quota_exceeded"]}, "standard", "hard_error", 1),
    "deadline": ({"interpret": ["slow", "slow"]}, "standard", "degraded", None),
}


def claim_variant(variant):
    base = load_claim_case(ROOT / "data/edge_cases/standard.json")
    data = base.model_dump()
    if variant == "rejection":
        data["outside_permitted_geography"] = True
    elif variant == "fraud":
        data["customer_claim_history"] = {
            "prior_claim_count": 3,
            "observation_window_months": 12,
            "as_of_date": base.claim_submitted_date,
            "claim_records": None,
        }
    elif variant == "missing":
        data["documents_submitted"] = [
            d for d in base.documents_submitted if d.document_type != "claim_form"
        ]
    elif variant == "late":
        data["incident_date"] = base.claim_submitted_date - timedelta(days=31)
    return ClaimInput.model_validate(data)


class FaultProvider:
    def __init__(self, claim, actions):
        self.claim, self.actions = claim, actions
        self.counts = {"interpret": 0, "explain": 0}

    async def generate(self, *, response_model, payload, **kwargs):
        stage = "interpret" if response_model is InterpretationDraft else "explain"
        index = self.counts[stage]
        self.counts[stage] += 1
        sequence = self.actions.get(stage, ["good"])
        action = sequence[min(index, len(sequence) - 1)]
        if action == "slow":
            await asyncio.sleep(0.1)
        if action == "transient":
            raise ProviderError("connection_failed", retryable=True)
        if action == "malformed":
            raise ProviderError("invalid_structured_output")
        if action == "context":
            raise ProviderError("context_budget_exceeded", request_attempted=False)
        if action in {
            "authentication_failed",
            "permission_denied",
            "quota_exceeded",
            "refusal",
            "incomplete",
        }:
            raise ProviderError("incomplete_response" if action == "incomplete" else action)
        if stage == "interpret":
            value = InterpretationDraft(
                event_type="collision",
                event_evidence=[
                    {
                        "source_pointer": "/claim_description",
                        "quote": "invented quotation"
                        if action == "bad_quote"
                        else self.claim.claim_description,
                    }
                ],
                observations=[],
            )
        else:
            checked = payload["COMPUTED_POLICY_RESULT"]
            reasoning = " ".join(checked["reasoning_components"])
            if action == "wrong_route":
                reasoning = "Recommend Manual review."
            if action == "approval":
                reasoning += " The claim is approved; we will pay."
            label = "Low" if action == "low" else "High" if action == "high" else "Medium"
            value = WritingDraft(
                claim_summary="A reported collision is being assessed.",
                reasoning=reasoning,
                confidence_level=label,
                confidence_score={"Low": 1, "Medium": 2, "High": 3}[label],
                confidence_rationale="Synthetic fault-test confidence rationale.",
            )
        return ProviderReply(
            value,
            None,
            "synthetic_fault_provider",
            TokenUsage(input_tokens=20, output_tokens=10, total_tokens=30),
        )


async def run_faults(repeats=3):
    records = []
    for repeat in range(1, repeats + 1):
        for name, (actions, variant, expected, attempts) in FAULTS.items():
            claim = claim_variant(variant)
            config = Settings(
                _env_file=None,
                llm_provider="ollama",
                model_name="synthetic_fault_provider",
                max_retries=1,
                max_corrections=1,
                request_timeout_seconds=0.01 if name == "deadline" else 1,
                total_timeout_seconds=0.03 if name == "deadline" else 5,
            )
            try:
                run = await triage_claim(claim, config, provider=FaultProvider(claim, actions))
            except LLMIntegrationError as exc:
                status, calls = "hard_error", exc.calls
                valid = expected == status and len(calls) == attempts
                row = {"error": exc.code}
            else:
                status, calls = run.output.metadata.processing_status, run.calls
                route = run.output.recommended_routing
                expected_route = (
                    "Rejection review"
                    if variant == "rejection"
                    else "Fraud review"
                    if variant == "fraud"
                    else "Standard processing"
                    if status == "completed" and variant == "standard"
                    else "Manual review"
                )
                valid = expected == status and route == expected_route
                valid &= len(calls) == attempts if attempts is not None else len(calls) <= 2
                valid &= status != "degraded" or run.output.confidence_score == 1
                valid &= "approved" not in run.output.reasoning
                if name == "unsent_context":
                    valid &= (
                        run.output.metadata.provider_requests == 0
                        and run.output.metadata.usage is None
                    )
                row = {
                    "route": route,
                    "confidence": run.output.confidence_level,
                    "client_generation_attempts": run.output.metadata.provider_requests,
                    "aggregate_usage_unknown": run.output.metadata.usage is None,
                }
            records.append(
                {
                    "fault": name,
                    "repeat": repeat,
                    "actual_inference": False,
                    "status": status,
                    "passed": bool(valid),
                    **row,
                    "attempts": len(calls),
                    "validation_codes": [list(c.validation_issues) for c in calls],
                }
            )
    return records


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repeats", type=int, choices=range(1, 6), default=3)
    parser.add_argument("--output-dir", type=Path, default=ROOT / "reports/evaluation")
    args = parser.parse_args()
    rows = asyncio.run(run_faults(args.repeats))
    report = {
        "artifact_kind": "simulated_provider_fault_evaluation",
        "actual_inference": False,
        "http_requests": 0,
        "created_at": datetime.now(UTC).isoformat(),
        "source_sha256": source_hashes(),
        "rows": rows,
        "passed": sum(r["passed"] for r in rows),
        "total": len(rows),
        "note": "Injected provider/counts test service reliability, not model quality.",
    }
    args.output_dir.mkdir(parents=True, exist_ok=True)
    path = args.output_dir / f"faults_{uuid4().hex[:8]}.json"
    with path.open("x") as stream:
        stream.write(json.dumps(report, indent=2) + "\n")
    print(
        json.dumps(
            {
                "report": str(path),
                "passed": report["passed"],
                "total": len(rows),
                "actual_inference": False,
            }
        )
    )
    return 0 if report["passed"] == len(rows) else 1


if __name__ == "__main__":
    raise SystemExit(main())
