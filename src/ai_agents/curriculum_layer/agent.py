"""Facade for the curriculum-layer graph: one function, one result dict."""

from __future__ import annotations

import os
from collections.abc import Callable
from typing import Any

from ..llm import LLMCaller, Tier, make_llm_factory
from .graph import CurriculumLayerState, build_agent
from .tools import (
    CurriculumRepository,
    build_curriculum_repository_from_env,
)

__all__ = ["build_agent", "run_curriculum_layer", "serialise_message"]


def serialise_message(message: Any) -> dict[str, Any]:
    payload: dict[str, Any] = {
        "role": getattr(message, "type", type(message).__name__),
        "content": getattr(message, "content", ""),
    }
    name = getattr(message, "name", None)
    if name:
        payload["name"] = name
    tool_call_id = getattr(message, "tool_call_id", None)
    if tool_call_id:
        payload["tool_call_id"] = tool_call_id
    tool_calls = getattr(message, "tool_calls", None)
    if tool_calls:
        payload["tool_calls"] = tool_calls
    return payload


async def run_curriculum_layer(
    *,
    scope: str = "factor_theorem",
    max_units: int = 5,
    dry_run: bool = False,
    api_key: str | None = None,
    llm_factory: Callable[[Tier], LLMCaller] | None = None,
    repository: CurriculumRepository | None = None,
    tier: Tier = "thinking",
) -> dict[str, Any]:
    """Run one curriculum-layer pass and return the compact result."""
    owned_repository = None
    if llm_factory is None:
        resolved_api_key = api_key or os.getenv("OPENROUTER_API_KEY")
        if not resolved_api_key:
            raise RuntimeError(
                "Set OPENROUTER_API_KEY or pass llm_factory/run_curriculum_layer"
            )
        llm_factory = make_llm_factory(resolved_api_key)

    if repository is None:
        repository = build_curriculum_repository_from_env()
        owned_repository = repository

    agent = build_agent(
        llm_factory=llm_factory,
        repository=repository,
        tier=tier,
    )
    state: CurriculumLayerState = {
        "scope": scope,
        "max_units": max_units,
        "dry_run": dry_run,
    }
    try:
        result = await agent.ainvoke(
            state,
            config={
                "run_name": "curriculum_layer",
                "tags": ["curriculum-layer", "main-graph"],
            },
        )
    finally:
        if owned_repository is not None:
            await owned_repository.close()

    curriculum = result.get("curriculum") or {}
    units = curriculum.get("units") or []
    return {
        "source": curriculum.get("source", "EDB 2017 curriculum guide (seed extract)"),
        "scope": curriculum.get("scope", scope),
        "curriculum_counts": {
            "units": len(units),
            "objectives": sum(len(u.get("objectives") or []) for u in units),
            "stages": len(curriculum.get("stages") or []),
            "strands": len(curriculum.get("strands") or []),
            "grades": len(curriculum.get("grades") or []),
            "knowledge_nodes": len(curriculum.get("knowledge_nodes") or []),
            "semantic_edges": len(curriculum.get("semantic_edges") or []),
            "chapters": len(curriculum.get("chapters") or []),
        },
        "llm_review": result.get("llm_review"),
        "validation": result.get("validation") or {},
        "write_result": result.get("write_result")
        or {"applied": False, "reason": "not_reached", "counts": {}},
        "error": result.get("error"),
        "warnings": result.get("warnings") or [],
        "usage": result.get("usage") or {},
        "messages": [
            serialise_message(message) for message in (result.get("messages") or [])
        ],
    }
