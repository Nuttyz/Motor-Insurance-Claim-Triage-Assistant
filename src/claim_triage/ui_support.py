"""Input-only UI helpers and the explicit local assessment boundary; no Streamlit state."""

import hashlib
import json
from dataclasses import dataclass
from importlib.resources import files

from pydantic import ValidationError

from claim_triage.config import Settings
from claim_triage.local_runtime import LocalRuntime, LocalRuntimeError, inspect_local_runtime
from claim_triage.schemas import ClaimInput, DocumentEvidence, FieldProvenance
from claim_triage.service import LLMRun, degraded_claim, triage_claim

MAX_INPUT_BYTES = 1_048_576
DEMO_LABELS = (
    "New claim",
    "Case 1 · Parked vehicle collision",
    "Case 2 · Street-racing collision",
    "Case 3 · Vehicle theft",
    "Case 4 · Severe damage and unclear photo",
    "Case 5 · Flood reported after 45 days",
)


class UIError(Exception):
    """Static codes and sanitized field paths, never rejected input or raw exceptions."""

    def __init__(self, code, fields=()):
        self.code, self.fields = code, tuple(fields)
        super().__init__(code)


@dataclass(frozen=True)
class Assessment:
    claim: ClaimInput
    run: LLMRun
    runtime: LocalRuntime | None
    signature: str


def load_demo(number: int) -> ClaimInput:
    if number == 0:
        return ClaimInput(claim_id="NEW-CLAIM")
    if number not in range(1, 6):
        raise UIError("case_unavailable")
    # Wheel includes these exact canonical input files, never evaluation answers.
    resource = files("claim_triage").joinpath("resources", "cases", f"case_{number}.json")
    if resource.is_file():
        return ClaimInput.model_validate_json(resource.read_text(encoding="utf-8"))
    # Editable installs run directly from the reviewed project inputs.
    from pathlib import Path

    path = Path(__file__).resolve().parents[2] / "data" / "cases" / f"case_{number}.json"
    try:
        return ClaimInput.model_validate_json(path.read_bytes())
    except (OSError, ValueError):
        raise UIError("case_unavailable") from None


def parse_history(raw: str):
    if len(raw.encode()) > MAX_INPUT_BYTES:
        raise UIError("input_too_large")
    try:
        return json.loads(raw)
    except (ValueError, RecursionError):
        raise UIError("invalid_history_json", ("customer_claim_history",)) from None


def edited_claim(base: ClaimInput, payload: dict) -> ClaimInput:
    """Retain original provenance for unchanged sections; label edited sections honestly."""
    try:
        if len(json.dumps(payload, ensure_ascii=False).encode()) > MAX_INPUT_BYTES:
            raise UIError("input_too_large")
        original = base.model_dump(mode="json", exclude={"provenance"})
        changed = {key for key in original if payload.get(key) != original[key]}
        # Session state may retain models created before Streamlit reloads a module.
        provenance = [
            p.model_dump(mode="json")
            for p in base.provenance
            if p.field_pointer.split("/")[1] not in changed
        ]
        provenance.extend(
            FieldProvenance(
                field_pointer=f"/{key}",
                origin="user_provided",
                note="Section edited in the Streamlit interface; original fixture labels removed.",
            ).model_dump(mode="json")
            for key in sorted(changed)
        )
        return ClaimInput.model_validate({**payload, "provenance": provenance})
    except ValidationError as exc:
        # Unknown property names can themselves contain secrets or hostile text.
        safe_names = (
            set(ClaimInput.model_fields)
            | set(DocumentEvidence.model_fields)
            | {
                "prior_claim_count",
                "observation_window_months",
                "as_of_date",
                "claim_records",
                "records_completeness",
                "notes",
                "submitted_date",
            }
        )
        paths = []
        for error in exc.errors(include_input=False, include_context=False):
            parts = [
                str(part) if isinstance(part, int) or part in safe_names else "[field]"
                for part in error["loc"]
            ]
            paths.append(
                ".".join(parts) or "claim (check dates, unique IDs, and reason assessment)"
            )
        raise UIError("invalid_claim", tuple(dict.fromkeys(paths))) from None
    except (ValueError, TypeError, RecursionError):
        raise UIError("invalid_claim") from None


def assessment_signature(claim: ClaimInput, settings: Settings) -> str:
    configuration = settings.model_dump(mode="json", exclude={"openai_api_key"})
    raw = json.dumps(
        {"claim": claim.model_dump(mode="json"), "settings": configuration},
        sort_keys=True,
        separators=(",", ":"),
    )
    return hashlib.sha256(raw.encode()).hexdigest()


async def assess_local(claim: ClaimInput, settings: Settings) -> Assessment:
    if settings.llm_provider != "ollama":
        raise UIError("local_provider_required")
    if settings.missing_api_settings():
        raise UIError("missing_model")
    try:
        runtime = await inspect_local_runtime(settings)
    except LocalRuntimeError as exc:
        if str(exc) != "local_runtime_unavailable":
            raise
        runtime = None
        run = degraded_claim(claim, settings, "local_runtime_unavailable")
    else:
        run = await triage_claim(claim, settings)
    return Assessment(claim, run, runtime, assessment_signature(claim, settings))
