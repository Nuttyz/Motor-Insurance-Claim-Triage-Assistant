"""Two-stage LLM workflow around the deterministic policy boundary."""

import asyncio
import hashlib
from datetime import UTC, datetime
from time import monotonic
from typing import Literal
from uuid import uuid4

from pydantic import Field, ValidationError

from claim_triage.config import Settings
from claim_triage.facts import ClaimFacts, validate_facts
from claim_triage.llm_contracts import ExplanationDraft, InterpretationDraft
from claim_triage.policy import load_policy
from claim_triage.prompting import claim_context, load_prompt
from claim_triage.provider import OpenAIProvider, ProviderError, StructuredProvider
from claim_triage.rules import PolicyCheckResult, evaluate_claim
from claim_triage.schemas import (
    AssessmentReference,
    ClaimInput,
    Contract,
    RunMetadata,
    TokenUsage,
    TriageOutput,
    resolve_pointer,
    validate_output_context,
)


class CallTrace(Contract):
    stage: Literal["interpret", "explain"]
    attempt: int
    status: Literal["response_completed", "failed"]
    elapsed_ms: float
    prompt_version: str
    prompt_sha256: str
    response_schema_sha256: str | None = None
    response_id: str | None = None
    model_name: str | None = None
    usage: TokenUsage | None = None
    error_code: str | None = None


class LLMRun(Contract):
    output: TriageOutput
    interpreted_facts: ClaimFacts
    policy_result: PolicyCheckResult
    calls: tuple[CallTrace, ...]
    usage_complete: bool
    input_sha256: str
    request_timeout_seconds: float
    total_timeout_seconds: float
    max_retries: int
    max_output_tokens: int
    provider_configuration: dict[str, str | int | bool] = Field(default_factory=dict)


class LLMIntegrationError(Exception):
    def __init__(self, code: str, stage: str, calls: tuple[CallTrace, ...]):
        self.code, self.stage, self.calls = code, stage, calls
        super().__init__(f"{stage}: {code}")


def _visible_evidence(view, refs):
    for ref in refs:
        value = resolve_pointer(view, ref.source_pointer)
        if isinstance(value, str) and ref.quote is None:
            raise ValueError("Narrative citations require an exact quote")


async def triage_claim(
    claim: ClaimInput, settings: Settings, *, provider: StructuredProvider | None = None
) -> LLMRun:
    """Return a completed result only after both stages and application checks pass.

    Injected providers are a testing seam; production creates the real adapter.
    Errors expose safe codes/traces, never a fabricated completed AI assessment.
    """
    owned = provider is None
    if provider is not None:
        active = provider
    elif settings.llm_provider == "ollama":
        from claim_triage.ollama_provider import OllamaProvider

        active = OllamaProvider(settings)
    else:
        active = OpenAIProvider(settings)
    try:
        return await _triage(claim, settings, active)
    finally:
        if owned:
            await active.aclose()


async def _triage(claim, settings, provider):
    started = monotonic()
    deadline = started + settings.total_timeout_seconds
    registry = load_policy()
    policy = registry.effective(repeated_claims_threshold=settings.repeated_claims_threshold)
    view = claim_context(claim)
    traces = []
    prompts = {}

    async def stage(name, response_model, payload):
        prompt = load_prompt(
            name, registry, policy.repeated_claims_threshold, settings.llm_provider
        )
        prompts[name] = prompt
        for attempt in range(1, settings.max_retries + 2):
            remaining = deadline - monotonic()
            if remaining <= 0:
                raise LLMIntegrationError("total_deadline_exceeded", name, tuple(traces))
            call_started = monotonic()
            try:
                async with asyncio.timeout(min(remaining, settings.request_timeout_seconds)):
                    reply = await provider.generate(
                        response_model=response_model,
                        instructions=prompt.instructions,
                        payload=payload,
                        timeout_seconds=min(remaining, settings.request_timeout_seconds),
                    )
            except (ProviderError, TimeoutError) as exc:
                code = exc.code if isinstance(exc, ProviderError) else "provider_timeout"
                retryable = exc.retryable if isinstance(exc, ProviderError) else True
                traces.append(
                    CallTrace(
                        stage=name,
                        attempt=attempt,
                        status="failed",
                        elapsed_ms=(monotonic() - call_started) * 1000,
                        prompt_version=prompt.version,
                        prompt_sha256=prompt.sha256,
                        error_code=code,
                    )
                )
                if retryable and attempt <= settings.max_retries:
                    remaining = deadline - monotonic()
                    if remaining > 0:
                        await asyncio.sleep(min(0.25, remaining))
                        continue
                raise LLMIntegrationError(code, name, tuple(traces)) from None
            traces.append(
                CallTrace(
                    stage=name,
                    attempt=attempt,
                    status="response_completed",
                    elapsed_ms=(monotonic() - call_started) * 1000,
                    prompt_version=prompt.version,
                    prompt_sha256=prompt.sha256,
                    response_id=reply.response_id,
                    model_name=reply.model_name,
                    response_schema_sha256=reply.response_schema_sha256,
                    usage=reply.usage,
                )
            )
            if monotonic() > deadline:
                raise LLMIntegrationError("total_deadline_exceeded", name, tuple(traces))
            if not isinstance(reply.value, response_model):
                raise LLMIntegrationError("invalid_structured_output", name, tuple(traces))
            return reply.value
        raise RuntimeError("Unreachable request loop")

    draft = await stage("interpret", InterpretationDraft, {"CLAIM_DATA": view})
    try:
        facts = ClaimFacts(
            claim_id=claim.claim_id,
            interpretation_source="llm",
            **draft.model_dump(),
        )
        validate_facts(claim, facts)
        _visible_evidence(view, facts.event_evidence)
        for observation in facts.observations:
            _visible_evidence(view, observation.evidence)
    except ValueError:
        raise LLMIntegrationError(
            "invalid_interpretation_grounding", "interpret", tuple(traces)
        ) from None
    policy_result = evaluate_claim(claim, facts=facts, registry=registry, effective_policy=policy)
    payload = {
        "CLAIM_DATA": view,
        "INTERPRETED_FACTS": facts.model_dump(mode="json", exclude={"claim_id"}),
        "COMPUTED_POLICY_RESULT": policy_result.model_dump(
            mode="json",
            exclude={
                "claim_id",
                "policy",
                "effective_policy_fingerprint",
                "narrative_interpretation",
                "human_review_required",
                "ai_generated",
            },
        ),
    }
    explanation = await stage("explain", ExplanationDraft, payload)
    try:
        reasoning = explanation.reasoning.casefold()
        if policy_result.recommended_routing.casefold() not in reasoning or any(
            route.casefold() in reasoning
            for route in policy.operational.route_precedence
            if route != policy_result.recommended_routing
        ):
            raise ValueError("Reasoning must name only the computed route")
        if explanation.confidence_level == "High" and (
            policy_result.initial_coverage_assessment in {"Possibly covered", "Cannot determine"}
            or any(f.state == "conflict" for f in policy_result.risk_flags)
            or any(o.value is None for o in facts.observations)
        ):
            raise ValueError("High confidence is unsupported by material uncertainty")
        for ref in explanation.references:
            _visible_evidence(view, ref.evidence)
        reasoning_rules = {
            rule
            for ref in explanation.references
            if ref.output_pointer == "/reasoning"
            for rule in ref.source_rule_ids
        }
        if policy_result.routing_rule_id not in reasoning_rules:
            raise ValueError("Reasoning must cite the actual routing rule")
        refs = list(explanation.references)
        for target, findings in [
            ("missing_information", policy_result.missing_information),
            ("risk_flags", policy_result.risk_flags),
        ]:
            refs.extend(
                AssessmentReference(
                    output_pointer=f"/{target}/{i}",
                    source_rule_ids=f.source_rule_ids,
                    interpretation_ids=f.interpretation_ids,
                    evidence=f.evidence,
                )
                for i, f in enumerate(findings)
            )
        refs.append(
            AssessmentReference(
                output_pointer="/recommended_routing",
                source_rule_ids=(policy_result.routing_rule_id,),
                interpretation_ids=("INT-06", "INT-12"),
            )
        )
        refs.append(
            AssessmentReference(
                output_pointer="/initial_coverage_assessment",
                source_rule_ids=policy_result.coverage_rule_ids,
                interpretation_ids=("INT-09",),
            )
        )
        usage_complete = all(
            call.usage is not None
            and call.usage.input_tokens is not None
            and call.usage.output_tokens is not None
            for call in traces
        )
        usage = (
            TokenUsage(
                input_tokens=sum(call.usage.input_tokens for call in traces),
                output_tokens=sum(call.usage.output_tokens for call in traces),
                total_tokens=sum(
                    call.usage.input_tokens + call.usage.output_tokens for call in traces
                ),
            )
            if usage_complete
            else None
        )
        prompt_version = "/".join(
            f"{prompts[p].version}@{prompts[p].sha256}" for p in ["interpret", "explain"]
        )
        output = TriageOutput(
            claim_summary=explanation.claim_summary,
            initial_coverage_assessment=policy_result.initial_coverage_assessment,
            missing_information=tuple(f.message for f in policy_result.missing_information),
            risk_flags=tuple(f.message for f in policy_result.risk_flags),
            recommended_routing=policy_result.recommended_routing,
            reasoning=explanation.reasoning,
            confidence_level=explanation.confidence_level,
            confidence_score=explanation.confidence_score,
            confidence_rationale=explanation.confidence_rationale,
            remarks=policy_result.remarks,
            metadata=RunMetadata(
                claim_id=claim.claim_id,
                run_id=uuid4(),
                generated_at=datetime.now(UTC),
                policy=policy,
                effective_policy_fingerprint=policy.fingerprint,
                processing_status="completed",
                generation_mode="live_llm",
                provider=settings.llm_provider,
                model_name=settings.model_name,
                prompt_version=prompt_version,
                provider_requests=len(traces),
                latency_ms=(monotonic() - started) * 1000,
                usage=usage,
                prior_claims_12m=policy_result.prior_claims_12m,
                references=tuple(refs),
            ),
        )
        validate_output_context(claim, output, registry, effective_policy=policy)
    except (ValueError, ValidationError):
        raise LLMIntegrationError(
            "invalid_explanation_grounding", "explain", tuple(traces)
        ) from None
    return LLMRun(
        output=output,
        interpreted_facts=facts,
        policy_result=policy_result,
        calls=tuple(traces),
        usage_complete=usage_complete,
        input_sha256=hashlib.sha256(claim.model_dump_json().encode()).hexdigest(),
        request_timeout_seconds=settings.request_timeout_seconds,
        total_timeout_seconds=settings.total_timeout_seconds,
        max_retries=settings.max_retries,
        max_output_tokens=settings.max_output_tokens,
        provider_configuration=(
            {
                "base_url": settings.ollama_base_url,
                "context_length": settings.ollama_context_length,
                "think": settings.ollama_think,
                "temperature": 0,
            }
            if settings.llm_provider == "ollama"
            else {}
        ),
    )
