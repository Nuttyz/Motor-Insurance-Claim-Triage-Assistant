# Streamlit claim-officer interface

From the project folder, start Ollama in one terminal and leave it running:

```bash
sh scripts/start_ollama.sh
```

In another terminal, start the interface:

```bash
.venv/bin/python -m streamlit run streamlit_app.py
```

Open `http://127.0.0.1:8501`. The project configuration binds Streamlit to loopback, disables usage telemetry, and uses a light theme. Input/result panels sit beside each other where space permits and wrap when narrower. The UI requires the verified Streamlit 1.67+ APIs. Stop Streamlit with Ctrl+C in its terminal; this does not stop Ollama. See [local AI setup](local_ai.md) for Ollama controls. Configure `.env` with `LLM_PROVIDER=ollama` and `MODEL_NAME=qwen3:8b`. Credentials are not entered in the UI or exported. The optional remote adapter is unavailable through this interface.

## Enter and assess a claim

1. Choose New claim or one of five synthetic cases in the sidebar, then select **Load selected claim**. Loading deliberately replaces the editor and clears its assessment. Changing the selector alone does not replace current edits.
2. Edit claim/customer identity, vehicle, calendar dates, and incident description. Empty optional fields remain unknown. No dates, zero history, routine documents, or incident cause are invented for a new claim.
3. Edit the document table. Submission, quality, evidence subject, and descriptions remain separate. Add/delete rows using the table controls; new observations receive stable application IDs. A known empty table differs from an unknown inventory. Only submitted evidence can have assessed quality. The prototype uses descriptions/metadata and does not inspect attachments or perform OCR/image analysis.
4. Expand **Claim history** to edit the scoped history object and dated records as JSON. `null` preserves unknown history. For example, `{"prior_claim_count": 0, "observation_window_months": 12, "as_of_date": "2026-11-22"}` explicitly asserts a scoped zero; use it only when that is known. Dated records and completeness are supported by the full input contract. Expand additional incident/filing details to edit structured facts and any officer assessment of a late reason. Unknown reason validity is retained unless an assessment source is supplied.
5. Set the prior-claims trigger in the sidebar if needed. It defaults to the configured value (3), uses 12 calendar months anchored to submission, and excludes the current claim. This changes only the current browser session/run, not `.env` or the policy registry.
6. Select **Validate input** for an offline check or **Run local triage** for actual local inference. Validation lists sanitized field paths without echoing rejected values. Invalid input/setup blocks inference. Progress covers inventory verification and the shared two-stage interpretation/policy/explanation service.

The form can be edited across reruns; model execution requires the Run button. Editing the input or effective runtime settings clears an existing assessment and its downloads. Reference selection, validation, and downloads do not rerun inference. Download buttons rerender the app so pending committed edits can invalidate a stale result; rerenders alone never request a model assessment. As with normal web inputs, commit an edit by leaving the field before downloading.

## Review and export

The result panel shows all seven required headings, confidence score/rationale, and any theft-photo remark. Confidence is High/3, Medium/2, Low/1: an ordinal assessment confidence, not an approval probability or document-completeness score. A human claim officer retains every final decision.

Completed local assessments have a completed status. Recoverable model/server failures show a prominent **Degraded assessment** warning, Low/1 confidence, and deterministic findings. Supported specialist referrals remain; an unverified Standard route becomes Manual review. Invalid setup/model inventory/authentication/policy and unexpected application failures show safe errors with no result download. No cloud provider is called as fallback. See [reliability behavior](reliability.md).

**Policy and evidence references** lets the reviewer select a result field, inspect source policy wording/PDF page separately from agreed prototype interpretations, and view actual input evidence. Technical run identity, status/fallback code, latency, token usage, effective threshold, and installed model identity are collapsed under **Run details**. Missing measurements remain unknown.

**Download result JSON** exports exactly the displayed `TriageOutput`, including status, remarks, confidence, and audit metadata. **Download assessed input JSON** exports the immutable input snapshot used for that result, with provenance. Unchanged synthetic fields retain their original provenance; an edited section is labeled user-provided and its old fixture labels are removed. Browser downloads use the browser's normal destination; the app does not automatically write claim files to the project.

Claim data/results stay in session memory, without shared data caching. Separate tabs have separate sessions; reloading/disconnecting may lose state, so download a result you need to retain. This is a loopback prototype without authentication or production access controls; do not expose it publicly. Session-state behavior follows [Streamlit's session documentation](https://docs.streamlit.io/develop/api-reference/caching-and-state/st.session_state).

## Verification and limits

The UI tests use Streamlit's [AppTest](https://docs.streamlit.io/develop/api-reference/app-testing/st.testing.v1.apptest) through actual service/provider code with synthetic local HTTP. They test all five inputs, case loading, field/table edits, provenance, thresholds, invalid inputs, stale results, session isolation, downloads, and completed/degraded/hard-error paths. Mocked HTTP is separate from measured local inference. Actual step-9 browser verification is recorded in `reports/integration/ui_verification.json`; it is historical integration evidence. Current software checks and the frozen model batch are reported separately in the [results report](../reports/test_results.md).

The interface inherits known extraction/prose limitations. A valid quote or schema does not establish entailment; some negative observations in step-8 evidence are insufficiently supported. Citations and deterministic decisions do not prove every sentence correct. Repeated development evaluation is complete in the [results report](../reports/test_results.md), with residual defects preserved. Broader independent evaluation, model-quality improvements and officer review remain necessary. There is no saved-result replay, automatic approval/payment, customer messaging, or insurer-system integration.

The source archive includes `streamlit_app.py` and `.streamlit/config.toml`. The wheel includes the UI modules and the five canonical input fixtures as resources; evaluation answers are excluded from runtime resources. From an installed wheel, run Streamlit on the installed `claim_triage/ui.py` path and configure the working directory's `.env`; the checkout command above is the simplest submission workflow.
