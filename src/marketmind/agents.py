"""MarketMind AI - specialist agents.

Strategy, content, lead and compliance agents. The compliance agent runs the
output guardrail and always requires human review.

Used by: orchestrator.py through run_specialists().
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, ValidationError

from marketmind.claim_support import support_report
from marketmind.guardrails import check_output
from marketmind.llm_client import chat
from marketmind.mcp.knowledge_server import mcp as knowledge_server
from marketmind.memory_store import relevant_approved_lessons
from marketmind.settings import PROMPTS_FILE, load_config
from marketmind.tools.gateway import configured_server, invoke_tool


@dataclass
class AgentMessage:
    sender: str
    purpose: str
    payload: dict[str, Any]
    warnings: list[str] = field(default_factory=list)


class ModelGenerationError(RuntimeError):
    """The configured model failed to produce valid, grounded output."""


class InvalidModelOutput(ModelGenerationError):
    """The model answered, but the answer was malformed or not grounded; one repair retry is allowed."""


MAX_GENERATION_ATTEMPTS = 2
MAX_REACT_TOOL_CALLS = 2


class GroundedClaim(BaseModel):
    model_config = ConfigDict(extra="forbid")

    claim: str = Field(min_length=1, max_length=500)
    source_ids: list[str] = Field(min_length=1, max_length=5)


class StrategyOutput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    angle: str = Field(min_length=1, max_length=500)
    audience_message: str = Field(min_length=1, max_length=500)
    claims: list[GroundedClaim] = Field(default_factory=list, max_length=10)


class StrategyTurn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    action: Literal["search", "final"] = "final"
    query: str = Field(default="", max_length=300)
    angle: str = Field(default="", max_length=500)
    audience_message: str = Field(default="", max_length=500)
    claims: list[dict[str, Any]] = Field(default_factory=list, max_length=10)


@dataclass
class ReactStrategyResult:
    message: AgentMessage
    evidence: list[dict[str, Any]]
    tool_calls: list[dict[str, Any]]
    trace: list[dict[str, Any]]


class GeneratedDraft(BaseModel):
    model_config = ConfigDict(extra="forbid")

    channel: str = Field(min_length=1, max_length=80)
    text: str = Field(min_length=1, max_length=4000)
    subject: str | None = Field(default=None, max_length=200)
    claims: list[GroundedClaim] = Field(min_length=1, max_length=10)


class ContentOutput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    drafts: list[GeneratedDraft] = Field(min_length=1, max_length=8)


def _channel_key(channel: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", channel.lower()).strip("_")


def _model_name() -> str:
    llm = load_config()["llm"]
    model = llm["ollama_model"] if llm["provider"] == "ollama" else llm.get("openrouter_model", "")
    return f"{llm['provider']}/{model}"


def _prompt(prompt_key: str, context: dict[str, Any]) -> dict[str, Any]:
    try:
        prompt_config = json.loads(PROMPTS_FILE.read_text(encoding="utf-8"))[prompt_key]
        examples_text = json.dumps(prompt_config.get("examples", []), ensure_ascii=False)
        system = "\n".join(
            [
                f"Role: {prompt_config['role']}",
                f"Context: {prompt_config['context']}",
                f"Task: {prompt_config['task']}",
                "Constraints:",
                *[f"- {item}" for item in prompt_config["constraints"]],
                f"Format: {prompt_config['format']}",
                f"Examples: {examples_text}",
            ]
        )
        try:
            response = chat(
                [
                    {"role": "system", "content": system},
                    {"role": "user", "content": json.dumps(context, ensure_ascii=False)},
                ],
                json_mode=True,
            )
        except (RuntimeError, ValueError) as exc:
            raise ModelGenerationError(f"The {prompt_key} model call failed: {exc}") from exc
        result = json.loads(response)
        if not isinstance(result, dict):
            raise ValueError("the response must be a JSON object")
        return result
    except (KeyError, OSError) as exc:
        raise ModelGenerationError(f"The {prompt_key} prompt could not be loaded: {exc}") from exc
    except (json.JSONDecodeError, ValidationError, ValueError) as exc:
        raise InvalidModelOutput(f"The {prompt_key} returned an invalid structured response: {exc}") from exc


def _validate_source_ids(items: list[GroundedClaim], evidence: list[dict[str, Any]]) -> None:
    valid_ids = {str(item["chunk_id"]) for item in evidence if item.get("chunk_id")}
    for item in items:
        unknown = set(item.source_ids) - valid_ids
        if unknown:
            raise InvalidModelOutput(
                f"Model output cited unknown evidence passage IDs: {', '.join(sorted(unknown))}. "
                f"Valid IDs are: {', '.join(sorted(valid_ids))}."
            )


def _drop_unsupported_claims(raw: dict[str, Any], evidence: list[dict[str, Any]]) -> dict[str, Any]:
    """Strategy claims without citations, or whose cited passages do not contain them, are discarded."""
    claims = raw.get("claims")
    if not isinstance(claims, list):
        return raw
    kept = [
        claim
        for claim in claims
        if isinstance(claim, dict)
        and isinstance(claim.get("source_ids"), list)
        and claim["source_ids"]
        and support_report(str(claim.get("claim", "")), [str(i) for i in claim["source_ids"]], evidence)["supported"]
    ]
    return {**raw, "claims": kept}


def _validate_support(items: list[GroundedClaim], evidence: list[dict[str, Any]]) -> None:
    for item in items:
        report = support_report(item.claim, item.source_ids, evidence)
        if not report["supported"]:
            detail = (
                f"numbers {report['missing_numbers']} are not in the cited passages"
                if report["missing_numbers"]
                else f"only {report['coverage']:.0%} of its key terms appear in the cited passages"
            )
            raise InvalidModelOutput(
                f"The claim '{item.claim[:120]}' is not supported by {', '.join(item.source_ids)}: {detail}. "
                "Cite the passage that states it, or remove the claim and any wording that relies on it."
            )


def _generate(
    prompt_key: str,
    context: dict[str, Any],
    schema: type[BaseModel],
    evidence: list[dict[str, Any]],
    claims_of,
    validate=None,
    normalize=None,
):
    """Call the model; on malformed or ungrounded output, retry once with the validation error as feedback."""
    prompt_context = context
    for attempt in range(MAX_GENERATION_ATTEMPTS):
        try:
            raw = _prompt(prompt_key, prompt_context)
            if normalize is not None:
                raw = normalize(raw, evidence)
            try:
                output = schema.model_validate(raw)
            except ValidationError as exc:
                raise InvalidModelOutput(f"The {prompt_key} output did not match its schema: {exc}") from exc
            _validate_source_ids(claims_of(output), evidence)
            _validate_support(claims_of(output), evidence)
            if validate is not None:
                validate(output)
            return output
        except InvalidModelOutput as exc:
            if attempt + 1 >= MAX_GENERATION_ATTEMPTS:
                raise
            prompt_context = {
                **context,
                "previous_attempt_error": str(exc)[:600],
                "instruction": "Your previous answer was rejected. Return corrected JSON that fixes this error.",
            }
    raise AssertionError("unreachable")


def strategy_agent(context: dict, *, use_llm: bool = False) -> AgentMessage:
    profile = context.get("company_context", {})
    if use_llm:
        evidence = context.get("evidence", [])
        output = _generate(
            "strategy_specialist",
            {
                "request": context.get("inputs", {}),
                "company_context": profile,
                "evidence": evidence,
            },
            StrategyOutput,
            evidence,
            lambda result: result.claims,
            normalize=_drop_unsupported_claims,
        )
        return AgentMessage(
            "strategy_agent",
            "evidence-grounded campaign strategy",
            {**output.model_dump(), "model": _model_name()},
        )
    return AgentMessage(
        "strategy_agent",
        "campaign angle",
        {
            "angle": f"Connect {profile.get('products', 'the product')} to the verified customer problem.",
            "audience": context.get("inputs", {}).get("audience", "not provided"),
            "must_verify": ["price", "performance claims", "certifications", "customer numbers"],
        },
    )


def react_strategy_agent(
    context: dict,
    *,
    use_llm: bool = False,
    prior_tool_calls: int = 0,
) -> ReactStrategyResult:
    """Run a bounded strategy-specialist think/search/observe loop using read-only knowledge search."""
    evidence = list(context.get("evidence", []))
    if not use_llm:
        return ReactStrategyResult(strategy_agent(context), evidence, [], [])

    trace: list[dict[str, Any]] = []
    tool_calls: list[dict[str, Any]] = []
    tool_searches = 0
    while True:
        raw = _prompt(
            "strategy_specialist",
            {
                "request": context.get("inputs", {}),
                "company_context": context.get("company_context", {}),
                "evidence": evidence,
                "tool_observations": trace,
                "allowed_tools": ["search_company_knowledge"],
                "tool_calls_remaining": MAX_REACT_TOOL_CALLS - tool_searches,
            },
        )
        try:
            turn = StrategyTurn.model_validate(raw)
        except ValidationError as exc:
            raise InvalidModelOutput(f"The strategy specialist returned an invalid ReAct step: {exc}") from exc

        if turn.action == "search":
            query = turn.query.strip()
            if not query:
                raise InvalidModelOutput("The strategy specialist requested a knowledge search without a query.")
            if tool_searches >= MAX_REACT_TOOL_CALLS:
                raise InvalidModelOutput("The strategy specialist exceeded its bounded knowledge-search budget.")
            result, event = invoke_tool(
                "research",
                configured_server("knowledge", knowledge_server),
                "search_company_knowledge",
                {"query": query, "limit": 5},
                prior_calls=prior_tool_calls + len(tool_calls),
            )
            tool_calls.append(event)
            if not result.get("ok"):
                raise ModelGenerationError(
                    f"The strategy specialist's knowledge search failed: {result.get('error', 'unknown tool error')}"
                )
            new_evidence = result.get("results", [])
            known_ids = {str(item.get("chunk_id")) for item in evidence}
            added = [item for item in new_evidence if str(item.get("chunk_id")) not in known_ids]
            evidence.extend(added)
            trace.append(
                {
                    "action": "search",
                    "query": query,
                    "observation": [
                        {"chunk_id": item.get("chunk_id"), "text": item.get("text")}
                        for item in new_evidence
                    ],
                }
            )
            tool_searches += 1
            continue

        normalized = _drop_unsupported_claims(
            {
                "angle": turn.angle,
                "audience_message": turn.audience_message,
                "claims": turn.claims,
            },
            evidence,
        )
        try:
            output = StrategyOutput.model_validate(normalized)
        except ValidationError as exc:
            raise InvalidModelOutput(f"The strategy specialist's final ReAct step was invalid: {exc}") from exc
        if not output.angle.strip() or not output.audience_message.strip():
            raise InvalidModelOutput("The strategy specialist's final ReAct step must include an angle and audience message.")
        _validate_source_ids(output.claims, evidence)
        _validate_support(output.claims, evidence)
        return ReactStrategyResult(
            AgentMessage(
                "strategy_agent",
                "evidence-grounded campaign strategy",
                {**output.model_dump(), "model": _model_name()},
            ),
            evidence,
            tool_calls,
            trace,
        )


def content_agent(context: dict, strategy: AgentMessage, *, use_llm: bool = False) -> AgentMessage:
    if use_llm:
        inputs = context.get("inputs", {})
        evidence = context.get("evidence", [])
        lesson_query = " ".join(
            [
                str(inputs.get("objective", "")),
                str(inputs.get("audience", "")),
                " ".join(inputs.get("channels", [])),
            ]
        )
        requested = {_channel_key(channel) for channel in inputs.get("channels", [])}
        requested_channels = inputs.get("channels", [])

        def check_channels(result: ContentOutput) -> None:
            keyed = {_channel_key(draft.channel) for draft in result.drafts}
            if (
                len(keyed) != len(result.drafts)
                or len(requested) != len(requested_channels)
                or len(result.drafts) != len(requested_channels)
                or keyed != requested
            ):
                raise InvalidModelOutput(
                    "The content specialist must return exactly one draft for each requested channel: "
                    f"{', '.join(requested_channels)}."
                )

        output = _generate(
            "content_specialist",
            {
                "request": inputs,
                "strategy": strategy.payload,
                "evidence": evidence,
                "approved_human_lessons": relevant_approved_lessons(lesson_query, limit=5),
            },
            ContentOutput,
            evidence,
            lambda result: [claim for draft in result.drafts for claim in draft.claims],
            check_channels,
        )
        keyed_drafts = {_channel_key(draft.channel): draft.model_dump() for draft in output.drafts}
        return AgentMessage(
            "content_agent",
            "evidence-grounded channel drafts",
            {
                "channels": inputs.get("channels", []),
                "drafts": keyed_drafts,
                "strategy_used": strategy.payload,
                "generation": {"status": "ai_generated", "model": _model_name()},
            },
        )
    return AgentMessage(
        "content_agent",
        "channel drafts",
        {
            "channels": context.get("inputs", {}).get("channels", []),
            "rule": "one message, one evidence-backed benefit, one CTA",
            "strategy_used": strategy.payload,
        },
    )


def lead_agent(context: dict) -> AgentMessage:
    return AgentMessage(
        "lead_agent",
        "lead qualification",
        {
            "fields": ["name", "company", "contact", "location", "requirement", "timeline"],
            "human_handoff_required": True,
        },
    )


def compliance_agent(context: dict, draft: AgentMessage) -> AgentMessage:
    text = str(draft.payload)
    result = check_output(text)
    return AgentMessage(
        "compliance_agent",
        "claims and safety review",
        {
            "allowed": result["allowed"],
            "hits": result["claim_or_safety_hits"],
            "human_review_required": True,
        },
    )


def run_specialists(context: dict) -> dict:
    strategy = strategy_agent(context)
    content = content_agent(context, strategy)
    lead = lead_agent(context)
    compliance = compliance_agent(context, content)
    return {
        "strategy": strategy.__dict__,
        "content": content.__dict__,
        "lead": lead.__dict__,
        "compliance": compliance.__dict__,
    }
