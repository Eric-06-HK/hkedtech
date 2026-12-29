"""Curriculum-layer LangGraph — read the EDB curriculum, validate, write Neo4j.

    EDB curriculum -> Tool 1 (read) -> LLM review -> Validator -> Tool 2 (Neo4j)

Topology (bottom of this file):

    START -> read_tool -> llm_run -> validate_units -> write_tool -> END
                 |
                 +-- read error --> END

The message trace is the one Louis sketched on the State Main page:

    SystemMessage   "You are ..."
    HumanMessage    read request
    AIMessage       "You have tools ..." + read_edb_curriculum tool call
    ToolMessage     read summary
    AIMessage       LLM advisory note (first N units)
    AIMessage       deterministic validation result (every unit)
    AIMessage       write tool call
    ToolMessage     Neo4j write counts

Only the deterministic validator decides whether Tool 2 runs.
"""

from __future__ import annotations

import json
from collections.abc import Callable
from typing import Annotated, Any, TypedDict

from langchain_core.messages import AIMessage, BaseMessage, HumanMessage, SystemMessage, ToolMessage
from langchain_core.runnables import RunnableConfig
from langgraph.graph import END, START, StateGraph
from langgraph.graph.message import add_messages
from pydantic import BaseModel, ConfigDict, Field, ValidationError

from ..llm import LLMCaller, Tier
from .tools import CurriculumRepository, curriculum_digest, read_edb_curriculum
from .validator import validate_curriculum

try:
    from ...common.llm_usage import add_usage
except ImportError:  # running with PYTHONPATH=src
    from common.llm_usage import add_usage


# ---------------------------------------------------------------------------
# State
# ---------------------------------------------------------------------------
def extend_lines(left: list[str] | None, right: list[str] | None) -> list[str]:
    return [*(left or []), *(right or [])]


class CurriculumLayerState(TypedDict, total=False):
    # input
    scope: str  # "factor_theorem" | "all"
    max_units: int  # units shown to the LLM; the validator checks every unit
    dry_run: bool

    # message trace (State Main)
    messages: Annotated[list[BaseMessage], add_messages]

    # tool 1 -> LLM review -> validator -> tool 2
    curriculum: dict[str, Any]
    llm_review: dict[str, Any]
    validation: dict[str, Any]
    write_result: dict[str, Any]

    # diagnostics
    error: str | None
    warnings: Annotated[list[str], extend_lines]
    usage: Annotated[dict, add_usage]


# ---------------------------------------------------------------------------
# Prompts and the advisory review contract
# ---------------------------------------------------------------------------
SYSTEM_PROMPT = (
    "You are the curriculum-layer agent for the HK secondary mathematics "
    "knowledge graph. You read the EDB curriculum through tools, never invent "
    "knowledge nodes, and defer to the deterministic validator."
)

TOOL_ANNOUNCEMENT = (
    "You have two tools: read_edb_curriculum (Tool 1: read the EDB curriculum) "
    "and write_curriculum_neo4j (Tool 2: modify Neo4j). I will call Tool 1 first, "
    "review the units, let the validator check every unit, and only then call Tool 2."
)


class LLMReview(BaseModel):
    """The LLM's advisory note. The deterministic validator is authoritative."""

    model_config = ConfigDict(extra="forbid")

    summary: str = Field(default="", max_length=2000)
    concerns: list[str] = Field(default_factory=list, max_length=20)


def parse_llm_review(value: object) -> tuple[dict[str, Any] | None, list[str]]:
    if not isinstance(value, dict):
        return None, ["LLM output must be a JSON object"]
    try:
        review = LLMReview.model_validate(value)
    except ValidationError as exc:
        first = exc.errors()[0]
        location = ".".join(str(part) for part in first.get("loc", ()))
        return None, [f"LLM output does not match schema at {location}: {first['msg']}"]
    return review.model_dump(mode="json"), []


def _review_prompt(curriculum: dict[str, Any], shown: int) -> str:
    digest = curriculum_digest(curriculum, max_units=shown)
    ids = [unit["id"] for unit in digest["units"]]
    return (
        "The read tool returned the EDB curriculum digest below. Reply with JSON only: "
        '{"summary": "one short paragraph", "concerns": ["..."]}.\n'
        f"The summary must say every unit has to be validated and mention the first "
        f"{len(ids)} unit(s): {', '.join(ids) or 'none'}.\n"
        "Your review is advisory: the deterministic validator checks every unit "
        "before anything is written to Neo4j.\n\n"
        "CURRICULUM DIGEST:\n"
        + json.dumps(digest, ensure_ascii=False, indent=2)
    )


# ---------------------------------------------------------------------------
# Node 1 — Tool 1: read the EDB curriculum
# ---------------------------------------------------------------------------
def _curriculum_summary(curriculum: dict[str, Any]) -> dict[str, Any]:
    units = curriculum.get("units") or []
    return {
        "source": curriculum.get("source"),
        "scope": curriculum.get("scope"),
        "units": len(units),
        "first_units": [unit.get("id") for unit in units[:5]],
        "learning_objectives": sum(len(unit.get("objectives") or []) for unit in units),
        "stages": len(curriculum.get("stages") or []),
        "strands": len(curriculum.get("strands") or []),
        "grades": len(curriculum.get("grades") or []),
        "knowledge_nodes": len(curriculum.get("knowledge_nodes") or []),
        "semantic_edges": len(curriculum.get("semantic_edges") or []),
        "chapters": len(curriculum.get("chapters") or []),
    }


def build_read_tool():
    async def read_tool(state: CurriculumLayerState) -> dict:
        scope = state.get("scope") or "factor_theorem"
        request = (
            f"Read the EDB curriculum (scope={scope!r}), review every unit, "
            "and prepare the validated records for Neo4j."
        )
        announcement = AIMessage(
            content=TOOL_ANNOUNCEMENT,
            tool_calls=[
                {
                    "name": "read_edb_curriculum",
                    "args": {"scope": scope},
                    "id": "call_read_edb_curriculum",
                    "type": "tool_call",
                }
            ],
        )
        prefix = [
            SystemMessage(content=SYSTEM_PROMPT),
            HumanMessage(content=request),
            announcement,
        ]
        try:
            curriculum = read_edb_curriculum(scope=scope)
        except Exception as exc:  # bad scope must stop cleanly
            error = f"read_edb_curriculum failed: {type(exc).__name__}: {exc}"
            return {
                "error": error,
                "messages": [
                    *prefix,
                    ToolMessage(
                        content=error,
                        name="read_edb_curriculum",
                        tool_call_id="call_read_edb_curriculum",
                        status="error",
                    ),
                ],
            }

        return {
            "curriculum": curriculum,
            "messages": [
                *prefix,
                ToolMessage(
                    content=json.dumps(_curriculum_summary(curriculum), ensure_ascii=False),
                    name="read_edb_curriculum",
                    tool_call_id="call_read_edb_curriculum",
                ),
            ],
        }

    return read_tool


# ---------------------------------------------------------------------------
# Node 2 — LLM run (advisory review)
# ---------------------------------------------------------------------------
def build_llm_run(llm_factory: Callable[[Tier], LLMCaller], *, tier: Tier = "thinking"):
    async def llm_run(state: CurriculumLayerState, config: RunnableConfig) -> dict:
        curriculum = state.get("curriculum") or {}
        shown = int(state.get("max_units") or 5)
        value, call = await llm_factory(tier)(
            [
                SystemMessage(content=SYSTEM_PROMPT),
                HumanMessage(content=_review_prompt(curriculum, shown)),
            ],
            "curriculum_llm_run",
            response_format="json",
            config=config,
        )
        usage = call.get("usage") or {}

        if not call.get("ok"):
            error = call.get("error") or "unknown error"
            review = {
                "summary": (
                    "Every unit must be validated. The advisory LLM review was "
                    "unavailable, so the deterministic validator will decide."
                ),
                "concerns": [],
            }
            return {
                "llm_review": review,
                "warnings": [f"LLM review failed ({error}); deterministic validation still runs"],
                "messages": [AIMessage(content=review["summary"])],
                "usage": usage,
            }

        review, errors = parse_llm_review(value)
        if review is None:
            reason = "; ".join(errors) or "malformed LLM review"
            review = {
                "summary": (
                    "Every unit must be validated. The advisory LLM output did not "
                    "match the schema, so the deterministic validator will decide."
                ),
                "concerns": [],
            }
            return {
                "llm_review": review,
                "warnings": [f"LLM review rejected ({reason}); deterministic validation still runs"],
                "messages": [AIMessage(content=review["summary"])],
                "usage": usage,
            }

        content = review["summary"] or "Every unit must be validated."
        if review["concerns"]:
            content = f"{content} Concerns: {' | '.join(review['concerns'][:3])}"
        return {
            "llm_review": review,
            "messages": [AIMessage(content=content)],
            "usage": usage,
        }

    return llm_run


# ---------------------------------------------------------------------------
# Node 3 — deterministic validator (every unit)
# ---------------------------------------------------------------------------
def build_validate_units():
    async def validate_units(state: CurriculumLayerState) -> dict:
        validation = validate_curriculum(state.get("curriculum") or {})
        checked = validation.get("units_checked") or []
        passed = sum(1 for unit in checked if unit["ok"])
        if validation["ok"]:
            first = [unit["unit_id"] for unit in checked[:5]]
            content = (
                f"Every unit validated: {passed}/{len(checked)} passed. "
                f"First {len(first)} unit(s): {', '.join(first)}."
            )
        else:
            errors = validation.get("errors") or []
            first_error = errors[0] if errors else "unknown validation error"
            content = (
                f"Every unit validated: {passed}/{len(checked)} passed, "
                f"{len(errors)} error(s). First: {first_error}. "
                "Neo4j was not modified."
            )
        return {
            "validation": validation,
            "warnings": validation.get("warnings") or [],
            "messages": [AIMessage(content=content)],
        }

    return validate_units


# ---------------------------------------------------------------------------
# Node 4 — Tool 2: modify Neo4j with the validated curriculum
# ---------------------------------------------------------------------------
def build_write_tool(repository: CurriculumRepository):
    async def write_tool(state: CurriculumLayerState) -> dict:
        validation = state.get("validation") or {}
        if not validation:
            return {
                "write_result": {"applied": False, "reason": "not_validated", "counts": {}},
                "messages": [AIMessage(content="No validation result; Neo4j was not modified.")],
            }
        if not validation.get("ok"):
            # validate_units already reported the failure in its AI message.
            return {
                "write_result": {
                    "applied": False,
                    "reason": "validation_failed",
                    "errors": len(validation.get("errors") or []),
                    "counts": {},
                }
            }
        if state.get("dry_run", False):
            return {
                "write_result": {"applied": False, "reason": "dry_run", "counts": {}},
                "messages": [
                    AIMessage(
                        content=(
                            "Validation passed for every unit, but this is a dry run. "
                            "Neo4j was not modified."
                        )
                    )
                ],
            }

        curriculum = state.get("curriculum") or {}
        announcement = AIMessage(
            content="Every unit passed validation. Writing to Neo4j with idempotent MERGE.",
            tool_calls=[
                {
                    "name": "write_curriculum_neo4j",
                    "args": {
                        "scope": curriculum.get("scope"),
                        "units": len(curriculum.get("units") or []),
                        "knowledge_nodes": len(curriculum.get("knowledge_nodes") or []),
                        "chapters": len(curriculum.get("chapters") or []),
                    },
                    "id": "call_write_curriculum_neo4j",
                    "type": "tool_call",
                }
            ],
        )
        try:
            counts = await repository.apply_curriculum(curriculum)
        except Exception as exc:
            message = f"write_curriculum_neo4j failed: {type(exc).__name__}: {exc}"
            return {
                "write_result": {
                    "applied": False,
                    "reason": "write_error",
                    "error": str(exc),
                    "counts": {},
                },
                "warnings": [message],
                "messages": [
                    announcement,
                    ToolMessage(
                        content=message,
                        name="write_curriculum_neo4j",
                        tool_call_id="call_write_curriculum_neo4j",
                        status="error",
                    ),
                ],
            }

        return {
            "write_result": {"applied": True, "reason": "applied", "counts": counts},
            "messages": [
                announcement,
                ToolMessage(
                    content=json.dumps({"ok": True, "counts": counts}, ensure_ascii=False),
                    name="write_curriculum_neo4j",
                    tool_call_id="call_write_curriculum_neo4j",
                ),
            ],
        }

    return write_tool


# ---------------------------------------------------------------------------
# Graph topology and facade
# ---------------------------------------------------------------------------
def route_after_read(state: CurriculumLayerState) -> str:
    return "__end__" if state.get("error") else "llm_run"


def build_curriculum_layer_graph(
    *,
    read_tool,
    llm_run,
    validate_units,
    write_tool,
    checkpointer=None,
):
    builder = StateGraph(CurriculumLayerState)
    builder.add_node("read_tool", read_tool)
    builder.add_node("llm_run", llm_run)
    builder.add_node("validate_units", validate_units)
    builder.add_node("write_tool", write_tool)

    builder.add_edge(START, "read_tool")
    builder.add_conditional_edges(
        "read_tool",
        route_after_read,
        {"llm_run": "llm_run", "__end__": END},
    )
    builder.add_edge("llm_run", "validate_units")
    builder.add_edge("validate_units", "write_tool")
    builder.add_edge("write_tool", END)
    return builder.compile(checkpointer=checkpointer)


def build_agent(
    *,
    llm_factory: Callable[[Tier], LLMCaller],
    repository: CurriculumRepository,
    tier: Tier = "thinking",
    checkpointer=None,
):
    """Compile read_tool -> llm_run -> validate_units -> write_tool."""
    return build_curriculum_layer_graph(
        read_tool=build_read_tool(),
        llm_run=build_llm_run(llm_factory, tier=tier),
        validate_units=build_validate_units(),
        write_tool=build_write_tool(repository),
        checkpointer=checkpointer,
    )
