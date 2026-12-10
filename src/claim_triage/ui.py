"""Local claim-officer interface. Inference runs only after an explicit button click."""

import asyncio
import json
from typing import get_args

import streamlit as st

from claim_triage.config import Settings
from claim_triage.local_runtime import LocalRuntimeError
from claim_triage.policy import PolicyRegistryError, load_policy
from claim_triage.provider import ConfigurationError
from claim_triage.schemas import (
    OUTPUT_HEADINGS,
    DocumentEvidence,
    DocumentType,
    EventType,
    EvidenceSubject,
    resolve_pointer,
)
from claim_triage.service import LLMIntegrationError
from claim_triage.ui_support import (
    DEMO_LABELS,
    MAX_INPUT_BYTES,
    UIError,
    assess_local,
    assessment_signature,
    edited_claim,
    load_demo,
    parse_history,
)


def _optional(value):
    return value if value and value.strip() else None


def _seed(base):
    st.session_state["base_claim"] = base
    st.session_state["editor_epoch"] = st.session_state.get("editor_epoch", 0) + 1
    st.session_state.pop("assessment", None)
    st.session_state.pop("notice", None)


def _error(error):
    messages = {
        "invalid_claim": "Check the highlighted field paths, date order, and evidence details.",
        "invalid_history_json": "Claim history must be valid JSON: an object or null for unknown.",
        "input_too_large": "Claim input exceeds 1 MiB. Shorten the history or descriptions.",
        "case_unavailable": "The selected example could not be loaded. Check the installation.",
        "local_provider_required": "Set LLM_PROVIDER=ollama in your local .env file.",
        "missing_model": "Set MODEL_NAME=qwen3:8b in your local .env file.",
        "local_model_not_found": "Download the configured model with Ollama, then try again.",
        "invalid_configuration": "Check the local .env settings and packaged policy resources.",
        "local_runtime_http_error": "The local server returned an error. Check Ollama.",
        "invalid_local_runtime_response": "The local model inventory is invalid. Check Ollama.",
        "interrupted": "Assessment interrupted. Review manually or run triage again.",
        "assessment_failed": "No validated result is available. Check settings or review manually.",
    }
    st.error(messages.get(error.code, messages["assessment_failed"]))
    for field in error.fields:
        st.text(field)


def _documents(base, key):
    known = st.checkbox("Document inventory is known", value=base is not None, key=key("known"))
    st.caption("Describe supplied evidence here. This prototype does not open or verify files.")
    if not known:
        st.caption("Inventory remains unknown; it will not be treated as an empty list.")
        return None
    fields = tuple(DocumentEvidence.model_fields)
    records = base or []
    # Empty Python lists otherwise become float columns and cannot accept text edits.
    columns = {
        field: [d[field] if d[field] is not None else "" for d in records] for field in fields
    }
    if not records:
        import pandas as pd

        columns = {field: pd.Series(dtype="str") for field in fields}
    edited = st.data_editor(
        columns,
        key=key("documents"),
        hide_index=True,
        num_rows="dynamic",
        column_order=["document_type", "status", "quality", "subject", "description"],
        column_config={
            "document_type": st.column_config.SelectboxColumn(
                "Document", options=get_args(DocumentType), required=True
            ),
            "status": st.column_config.SelectboxColumn(
                "Submission", options=["submitted", "missing", "unknown"], required=True
            ),
            "quality": st.column_config.SelectboxColumn(
                "Quality", options=["not_assessed", "adequate", "unclear"]
            ),
            "subject": st.column_config.SelectboxColumn(
                "Evidence subject", options=get_args(EvidenceSubject)
            ),
            "description": st.column_config.TextColumn("Description", max_chars=20000),
        },
    )
    rows = [dict(zip(edited, values, strict=True)) for values in zip(*edited.values(), strict=True)]
    existing = {r.get("document_id") for r in rows if r.get("document_id")}
    for index, row in enumerate(rows):
        if not row.get("document_id"):
            serial = index + 1
            while f"UI-DOC-{serial:03}" in existing:
                serial += 1
            row["document_id"] = f"UI-DOC-{serial:03}"
            existing.add(row["document_id"])
        for field in ("original_label", "description"):
            row[field] = _optional(row.get(field))
        row["quality"] = row.get("quality") or "not_assessed"
        row["subject"] = row.get("subject") or "unknown"
        row["status"] = row.get("status") or "unknown"
    return rows


def _editor(base):
    epoch = st.session_state["editor_epoch"]

    def key(name):
        return f"input_{epoch}_{name}"

    data = base.model_dump(mode="json", exclude={"provenance"})
    left, right = st.columns(2)
    data["claim_id"] = left.text_input(
        "Claim ID", value=data["claim_id"], max_chars=128, key=key("claim_id")
    )
    data["customer_id"] = _optional(
        right.text_input(
            "Customer ID (optional)",
            value=data["customer_id"] or "",
            max_chars=128,
            key=key("customer_id"),
        )
    )
    data["vehicle"] = _optional(
        st.text_input("Vehicle", value=data["vehicle"] or "", max_chars=1000, key=key("vehicle"))
    )
    left, right = st.columns(2)
    for field, label, column in [
        ("incident_date", "Incident date", left),
        ("claim_submitted_date", "Submission date", right),
    ]:
        data[field] = _optional(
            column.text_input(
                label,
                value=data[field] or "",
                placeholder="YYYY-MM-DD; leave blank if unknown",
                key=key(field),
            )
        )
    data["claim_description"] = _optional(
        st.text_area(
            "Incident description",
            value=data["claim_description"] or "",
            height=150,
            max_chars=20000,
            key=key("description"),
        )
    )

    st.markdown("**Documents and evidence**")
    data["documents_submitted"] = _documents(data["documents_submitted"], key)
    with st.expander("Claim history"):
        st.caption(
            "Keep null when unknown. Counts need a scope/date; dated records support the "
            "rolling 12-month check. The current claim is excluded."
        )
        history_raw = st.text_area(
            "History details (JSON)",
            value=json.dumps(data["customer_claim_history"], indent=2),
            height=220,
            max_chars=MAX_INPUT_BYTES,
            key=key("history"),
        )
    with st.expander("Additional incident and filing details"):
        event_options = [None, *get_args(EventType)]
        data["event_type"] = st.selectbox(
            "Reported event category",
            event_options,
            index=event_options.index(data["event_type"]),
            format_func=lambda v: "Unknown" if v is None else v.replace("_", " ").title(),
            key=key("event"),
        )
        for field, label in [
            ("third_party_involved", "Third party involved"),
            ("outside_permitted_geography", "Outside permitted geography"),
        ]:
            options = ["Unknown", "Yes", "No"]
            selected = st.selectbox(
                label, options, index={None: 0, True: 1, False: 2}[data[field]], key=key(field)
            )
            data[field] = {"Unknown": None, "Yes": True, "No": False}[selected]
        delay = st.text_input(
            "Separately reported delay in days (optional)",
            value=""
            if data["reported_submission_delay_days"] is None
            else str(data["reported_submission_delay_days"]),
            key=key("delay"),
        )
        data["reported_submission_delay_days"] = (
            int(delay) if delay.isascii() and delay.isdecimal() else delay or None
        )
        data["late_submission_reason"] = _optional(
            st.text_area(
                "Late-submission reason",
                value=data["late_submission_reason"] or "",
                max_chars=20000,
                key=key("late_reason"),
            )
        )
        validity = ["unknown", "valid", "invalid"]
        data["late_reason_validity"] = st.selectbox(
            "Officer assessment of the late reason",
            validity,
            index=validity.index(data["late_reason_validity"]),
            key=key("validity"),
        )
        data["late_reason_assessment_source"] = _optional(
            st.text_input(
                "Reason assessment source (required for valid/invalid)",
                value=data["late_reason_assessment_source"] or "",
                max_chars=1000,
                key=key("reason_source"),
            )
        )
    data["customer_claim_history"] = parse_history(history_raw)
    return edited_claim(base, data)


def _references(assessment, registry):
    output = assessment.run.output
    with st.expander("Policy and evidence references"):
        headings = dict(OUTPUT_HEADINGS)
        pointers = tuple(dict.fromkeys(r.output_pointer for r in output.metadata.references))
        selected = st.selectbox(
            "Inspect an assessment field",
            pointers,
            format_func=lambda p: (
                headings.get(p.split("/")[1], p.strip("/").replace("_", " "))
                + (f" · item {int(p.split('/')[-1]) + 1}" if p.split("/")[-1].isdigit() else "")
            ),
            key=f"references_{output.metadata.run_id}",
        )
        refs = [r for r in output.metadata.references if r.output_pointer == selected]
        for rule_id in dict.fromkeys(i for r in refs for i in r.source_rule_ids):
            rule = next(r for r in registry.source_rules if r.id == rule_id)
            st.markdown(f"**Source policy · {rule.id} · PDF page {rule.pdf_page}**")
            st.text(rule.source_text)
        for rule_id in dict.fromkeys(i for r in refs for i in r.interpretation_ids):
            rule = next(r for r in registry.interpretations if r.id == rule_id)
            st.markdown(f"**Agreed prototype interpretation · {rule.id}**")
            st.text(rule.decision)
        claim_data = assessment.claim.model_dump(mode="json")
        for pointer in dict.fromkeys(e.source_pointer for r in refs for e in r.evidence):
            st.text(f"Input evidence: {pointer}")
            value = resolve_pointer(claim_data, pointer)
            if isinstance(value, str):
                st.text(value)
            else:
                st.json(value, expanded=False)
        st.caption(
            "References identify checked sources. They do not prove every generated "
            "statement; review the original claim and policy."
        )


def _result(assessment, registry):
    output = assessment.run.output
    if output.metadata.processing_status == "degraded":
        st.warning(
            "Degraded assessment · Low confidence. Automated assessment failed or was "
            "unavailable; the findings below are deterministic checks for officer review."
        )
    else:
        st.success("Local assessment completed · Officer review required")
    st.caption(f"Assessed claim: {assessment.claim.claim_id}")
    for field, heading in OUTPUT_HEADINGS:
        st.subheader(heading)
        value = getattr(output, field)
        if isinstance(value, tuple):
            if not value:
                st.text("None identified.")
            for item in value:
                st.text("• " + item)
        else:
            st.text(value)
        if field == "confidence_level":
            st.caption(f"Score: {output.confidence_score}/3 · Ordinal, not a probability")
            st.text(output.confidence_rationale)
    if output.remarks:
        st.subheader("Remarks")
        for remark in output.remarks:
            st.text(remark)
    st.download_button(
        "Download result JSON",
        output.model_dump_json(indent=2),
        file_name=f"triage_{output.metadata.run_id}.json",
        mime="application/json",
        key="download_result",
        on_click="rerun",
        width="stretch",
    )
    _references(assessment, registry)
    with st.expander("Input used for this assessment"):
        st.json(assessment.claim.model_dump(mode="json"), expanded=False)
        st.download_button(
            "Download assessed input JSON",
            assessment.claim.model_dump_json(indent=2),
            file_name=f"claim_{output.metadata.run_id}.json",
            mime="application/json",
            key="download_input",
            on_click="rerun",
        )
    with st.expander("Run details"):
        st.json(
            {
                "run_id": str(output.metadata.run_id),
                "generated_at": output.metadata.generated_at.isoformat(),
                "processing_status": output.metadata.processing_status,
                "generation_mode": output.metadata.generation_mode,
                "fallback_reason": output.metadata.fallback_reason,
                "provider": output.metadata.provider,
                "model": output.metadata.model_name,
                "provider_requests": output.metadata.provider_requests,
                "latency_ms": output.metadata.latency_ms,
                "usage": output.metadata.usage.model_dump() if output.metadata.usage else None,
                "effective_policy_fingerprint": output.metadata.effective_policy_fingerprint,
                "repeated_claims_threshold": output.metadata.policy.repeated_claims_threshold,
                "runtime": assessment.runtime.model_dump() if assessment.runtime else None,
            },
            expanded=False,
        )


def main():
    st.set_page_config(page_title="Motor Claim Triage", page_icon="🚘", layout="wide")
    st.title("Motor Claim Triage")
    st.caption("A local assistant for the first review of a motor insurance claim")
    st.info(
        "Preliminary triage only. A human claim officer reviews the evidence and makes "
        "the final decision."
    )
    try:
        registry = load_policy()
    except PolicyRegistryError:
        _error(UIError("invalid_configuration"))
        return
    try:
        defaults = Settings()
    except (ValueError, OSError):
        defaults = None
    with st.sidebar:
        st.header("Prepare a claim")
        selected = st.selectbox(
            "Starting point",
            range(len(DEMO_LABELS)),
            format_func=lambda n: DEMO_LABELS[n],
            key="case_picker",
        )
        if st.button("Load selected claim", key="load_case", width="stretch"):
            try:
                _seed(load_demo(selected))
                st.session_state["source_label"] = DEMO_LABELS[selected]
            except (UIError, OSError, ValueError):
                _error(UIError("case_unavailable"))
        st.caption(
            "Loading replaces the current edits and clears its assessment. "
            "The five examples contain labeled synthetic background."
        )
        st.divider()
        st.subheader("History review trigger")
        threshold = st.number_input(
            "Prior claims required",
            min_value=1,
            value=defaults.repeated_claims_threshold if defaults else 3,
            step=1,
            key="threshold",
        )
        st.caption("Within 12 calendar months before submission, excluding the current claim.")
        with st.expander("Local model setup"):
            st.text(
                f"Model: {defaults.model_name or 'not configured'}"
                if defaults
                else "Settings need attention."
            )
            st.code("sh scripts/start_ollama.sh", language="bash")
            st.caption(
                "Configure LLM_PROVIDER=ollama and MODEL_NAME=qwen3:8b in .env. "
                "This interface uses local inference only."
            )
        st.caption(
            "Confidence: High = 3 · Medium = 2 · Low = 1. It describes assessment "
            "confidence, not document completeness or an approval probability."
        )
        st.caption(
            "An officer must assess narrative conflicts and inconsistent stories. "
            "Automated detection is deferred; concrete input consistency checks remain active."
        )

    if "base_claim" not in st.session_state:
        _seed(load_demo(0))
        st.session_state["source_label"] = DEMO_LABELS[0]
    settings = None
    config_error = None
    try:
        settings = Settings(repeated_claims_threshold=int(threshold))
        if settings.llm_provider != "ollama":
            config_error = UIError("local_provider_required")
        elif settings.missing_api_settings():
            config_error = UIError("missing_model")
    except (ValueError, OSError):
        config_error = UIError("invalid_configuration")

    # Keep fields readable beside an open sidebar; wrap panels on smaller windows.
    with st.container(horizontal=True, gap="large"):
        left = st.container(width=480)
        right = st.container(width=480)
    with left:
        st.header("Claim input")
        st.caption(st.session_state["source_label"])
        input_error = None
        claim = None
        try:
            claim = _editor(st.session_state["base_claim"])
        except UIError as exc:
            input_error = exc
        validate, run = st.columns(2)
        validate_clicked = validate.button("Validate input", key="validate", width="stretch")
        run_clicked = run.button(
            "Run local triage",
            key="run",
            type="primary",
            width="stretch",
            disabled=config_error is not None or input_error is not None,
        )
        if input_error:
            _error(input_error)
        elif validate_clicked:
            st.success("Input is valid. No model request was made.")
        if config_error:
            _error(config_error)

    signature = assessment_signature(claim, settings) if claim and settings else None
    old = st.session_state.get("assessment")
    stale = old is not None and (signature != old.signature or config_error is not None)
    if stale:
        st.session_state.pop("assessment", None)
    with right:
        st.header("Triage assessment")
        if run_clicked and claim is not None and not config_error:
            st.session_state.pop("assessment", None)
            with st.status("Assessing the claim locally…", expanded=True) as progress:
                st.write(
                    "Checking the installed model, interpreting the incident, and applying "
                    "the policy. The configured deadline limits generation time."
                )
                try:
                    assessment = asyncio.run(assess_local(claim, settings))
                except (UIError, LocalRuntimeError, LLMIntegrationError) as exc:
                    code = exc.code if hasattr(exc, "code") else str(exc)
                    progress.update(label="Assessment needs attention", state="error")
                    _error(UIError(code))
                except (ConfigurationError, PolicyRegistryError):
                    progress.update(label="Configuration needs attention", state="error")
                    _error(UIError("invalid_configuration"))
                except (KeyboardInterrupt, asyncio.CancelledError):
                    progress.update(label="Assessment interrupted", state="error")
                    _error(UIError("interrupted"))
                except Exception:
                    progress.update(label="Assessment unavailable", state="error")
                    _error(UIError("assessment_failed"))
                else:
                    st.session_state["assessment"] = assessment
                    progress.update(
                        label="Degraded result ready for review"
                        if assessment.run.output.metadata.processing_status == "degraded"
                        else "Local assessment ready for review",
                        state="complete",
                        expanded=False,
                    )
        assessment = st.session_state.get("assessment")
        if assessment:
            _result(assessment, registry)
        elif stale:
            st.info(
                "Input or settings changed. The previous assessment was cleared; run triage "
                "again for this input."
            )
        else:
            st.info(
                "Load an example or enter a claim, then select Run local triage. "
                "Results and JSON downloads will appear here."
            )


if __name__ == "__main__":
    main()
