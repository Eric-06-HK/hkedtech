"""Question -> Neo4j knowledge points + learner record (MVP).

    START -> extract -> resolve -> expand -> consult_learner -> persist -> END

- extract: one model call proposes knowledge labels (never node ids).
- resolve: Neo4j search maps each label to its best real KnowledgeNode.
- expand: project accepted nodes + semantic edges into a question graph.
- consult_learner: read prior :LEARNING / :Record when student_id is given.
- persist: write Question/ASSESSES + :Record/:LEARNING to Neo4j.
"""

from __future__ import annotations

import json
import os
from collections.abc import Callable
from typing import Any, TypedDict
from uuid import uuid4

from langchain_core.messages import HumanMessage, SystemMessage
from langchain_core.runnables import RunnableConfig
from langgraph.graph import END, START, StateGraph
from pydantic import BaseModel, ConfigDict, Field, ValidationError

from ..learner_records import LearnerRecordStore
from ..llm import LLMCaller, Tier, make_llm_factory
from .repository import (
    Neo4jKnowledgeGraphRepository,
    build_repository_from_env,
)

EXTRACT_PROMPT = """\
You analyse a secondary-school mathematics question and list the knowledge
points needed to solve it. Return JSON only:

{
  "question_type": "short archetype",
  "concepts": [
    {"label": "canonical knowledge-point name", "kind": "theorem|skill|concept|...", "importance": 0.0}
  ],
  "reasoning": "one short sentence"
}

Rules: list 1-8 genuinely required points; use the curriculum's canonical name;
never output node ids such as kn-...; JSON only.
"""


class ExtractedConcept(BaseModel):
    model_config = ConfigDict(extra="ignore")

    label: str = Field(min_length=1, max_length=200)
    kind: str = "unknown"
    importance: float = Field(default=0.5, ge=0.0, le=1.0)


class Extraction(BaseModel):
    model_config = ConfigDict(extra="ignore")

    question_type: str = ""
    concepts: list[ExtractedConcept] = Field(min_length=1, max_length=12)
    reasoning: str = ""


class QuestionState(TypedDict, total=False):
    question_text: str
    question_id: str
    language: str
    source: str
    student_id: str | None

    extraction: dict
    accepted: list[dict]
    unresolved: list[dict]
    graph: dict

    learner_context: dict | None
    persisted: bool
    record_id: str | None
    record_persisted: bool
    error: str | None
    warnings: list[str]
    usage: dict


def _add_warning(state: QuestionState, message: str) -> list[str]:
    return [*(state.get("warnings") or []), message]


def _normalise_weights(points: list[dict]) -> None:
    total = sum(point["weight"] for point in points)
    if total <= 0:
        for point in points:
            point["weight"] = round(1.0 / len(points), 6)
        return
    for point in points:
        point["weight"] = round(point["weight"] / total, 6)


# ---------------------------------------------------------------------------
# Node 1: LLM proposes labels
# ---------------------------------------------------------------------------
def build_extract(llm_factory: Callable[[Tier], LLMCaller]):
    async def extract(state: QuestionState, config: RunnableConfig) -> dict:
        context = {
            "question": state["question_text"],
            "language": state.get("language", "auto"),
        }
        value, call = await llm_factory("cheap")(
            [
                SystemMessage(content=EXTRACT_PROMPT),
                HumanMessage(content=json.dumps(context, ensure_ascii=False)),
            ],
            "question_extract",
            response_format="json",
            config=config,
        )
        usage = call.get("usage") or {}
        if not call.get("ok"):
            return {"error": f"model call failed: {call.get('error')}", "usage": usage}
        try:
            extraction = Extraction.model_validate(value)
        except ValidationError as exc:
            return {
                "error": f"model output did not match schema: {exc.errors()[0]['msg']}",
                "usage": usage,
            }
        return {"extraction": extraction.model_dump(mode="json"), "usage": usage}

    return extract


# ---------------------------------------------------------------------------
# Node 2: resolve labels against Neo4j
# ---------------------------------------------------------------------------
def build_resolve(repository: Neo4jKnowledgeGraphRepository):
    async def resolve(state: QuestionState) -> dict:
        concepts = (state.get("extraction") or {}).get("concepts") or []
        accepted: list[dict] = []
        unresolved: list[dict] = []
        for concept in concepts:
            label = str(concept.get("label") or "").strip()
            candidates = await repository.search_knowledge(label, limit=3) if label else []
            if not candidates:
                unresolved.append({"label": label, "reason": "no match in Neo4j"})
                continue
            best = candidates[0]
            accepted.append(
                {
                    "node_id": best["id"],
                    "label": best.get("name_en") or best.get("name_zh") or best["id"],
                    "weight": float(concept.get("importance") or 0.5),
                    "mode": "combined",
                    "confidence": round(min(1.0, float(best.get("score") or 0.0) / 100.0), 3),
                    "reason": "top Neo4j search match",
                }
            )

        # One entry per node: keep the first/highest weight, then normalise.
        unique: dict[str, dict] = {}
        for point in accepted:
            current = unique.get(point["node_id"])
            if current is None or point["weight"] > current["weight"]:
                unique[point["node_id"]] = point
        accepted = list(unique.values())
        if accepted:
            _normalise_weights(accepted)
        return {"accepted": accepted, "unresolved": unresolved}

    return resolve


# ---------------------------------------------------------------------------
# Node 3: project the question graph
# ---------------------------------------------------------------------------
def build_expand(repository: Neo4jKnowledgeGraphRepository):
    async def expand(state: QuestionState) -> dict:
        accepted = state.get("accepted") or []
        node_ids = [point["node_id"] for point in accepted]
        subgraph = await repository.subgraph(node_ids)
        question_id = state["question_id"]

        nodes: list[dict] = [
            {
                "id": question_id,
                "kind": "Question",
                "label": " ".join(state["question_text"].split())[:77],
                "text": state["question_text"],
                "in_question": True,
            }
        ]
        edges: list[dict] = []
        for point in accepted:
            node = subgraph["nodes"].get(point["node_id"]) or {}
            nodes.append(
                {
                    "id": point["node_id"],
                    "kind": node.get("kind") or "KnowledgeNode",
                    "label": node.get("name_en") or node.get("name_zh") or point["label"],
                    "label_zh": node.get("name_zh"),
                    "summary": node.get("summary"),
                    "unit": node.get("unit_en") or node.get("unit_zh"),
                    "stage": node.get("stage"),
                    "in_question": True,
                    "weight": point["weight"],
                    "confidence": point["confidence"],
                }
            )
            edges.append(
                {
                    "source": question_id,
                    "target": point["node_id"],
                    "type": "ASSESSES",
                    "in_question": True,
                    "weight": point["weight"],
                }
            )
        edges.extend(subgraph["edges"])

        graph = {
            "question": {
                "id": question_id,
                "text": state["question_text"],
                "language": state.get("language", "auto"),
                "question_type": (state.get("extraction") or {}).get("question_type", ""),
            },
            "nodes": nodes,
            "edges": edges,
            "unresolved": state.get("unresolved") or [],
            "meta": {
                "accepted": len(accepted),
                "unresolved": len(state.get("unresolved") or []),
                "warnings": list(state.get("warnings") or []),
                "usage": state.get("usage") or {},
            },
        }
        return {"graph": graph}

    return expand


# ---------------------------------------------------------------------------
# Node 4: read prior learner record from Neo4j
# ---------------------------------------------------------------------------
def build_consult_learner(record_store: LearnerRecordStore | None):
    async def consult_learner(state: QuestionState) -> dict:
        student_id = (state.get("student_id") or "").strip()
        if not student_id:
            return {}
        if record_store is None:
            return {"warnings": _add_warning(
                state, "student_id supplied but no learner record store configured"
            )}
        focus = [point["node_id"] for point in (state.get("accepted") or [])]
        try:
            context = await record_store.read_learner_context(
                student_id, focus_node_ids=focus, recent_limit=5
            )
        except Exception as exc:  # store failure must not block the analysis
            return {"warnings": _add_warning(state, f"learner record read failed: {exc}")}
        return {"learner_context": context}

    return consult_learner


# ---------------------------------------------------------------------------
# Node 5: write Question/ASSESSES + learner record to Neo4j
# ---------------------------------------------------------------------------
def build_persist(
    repository: Neo4jKnowledgeGraphRepository,
    record_store: LearnerRecordStore | None,
    *,
    enabled: bool = True,
):
    async def persist(state: QuestionState) -> dict:
        graph = state.get("graph")
        if not enabled or not graph:
            return {}
        warnings = list(state.get("warnings") or [])
        updates: dict[str, Any] = {}

        # 1. Question + ASSESSES (assessment layer only).
        persisted = False
        try:
            await repository.persist_question(
                {
                    "id": graph["question"]["id"],
                    "text": graph["question"]["text"],
                    "language": graph["question"].get("language", "auto"),
                    "question_type": graph["question"].get("question_type", ""),
                    "source": state.get("source", "manual"),
                },
                state.get("accepted") or [],
            )
            persisted = True
        except Exception as exc:
            warnings.append(f"Question was not saved to Neo4j: {exc}")
        updates["persisted"] = persisted

        # 2. Learner :Record + :LEARNING (same Neo4j).
        if record_store is not None:
            accepted = state.get("accepted") or []
            nodes = {node["id"]: node for node in graph.get("nodes") or []}
            skills = [
                {
                    "skill_id": point["node_id"],
                    "label": point.get("label") or point["node_id"],
                    "name": (nodes.get(point["node_id"]) or {}).get("label") or point.get("label"),
                    "name_zh": (nodes.get(point["node_id"]) or {}).get("label_zh"),
                    "kind": (nodes.get(point["node_id"]) or {}).get("kind"),
                    "stage": (nodes.get(point["node_id"]) or {}).get("stage"),
                    "weight": point["weight"],
                    "confidence": point["confidence"],
                    "mode": point.get("mode", "combined"),
                    "reason": point.get("reason", ""),
                }
                for point in accepted
            ]
            record = {
                "record_id": f"rec-{uuid4().hex}",
                "question_id": graph["question"]["id"],
                "student_id": state.get("student_id"),
                "question_text": graph["question"]["text"],
                "language": graph["question"].get("language", "auto"),
                "source": state.get("source", "manual"),
                "question_type": graph["question"].get("question_type", ""),
                "accepted": accepted,
                "unresolved": state.get("unresolved") or [],
                "warnings": warnings,
                "persisted_neo4j": persisted,
            }
            try:
                result = await record_store.record_analysis(record, skills)
                updates["record_id"] = result.get("record_id") or record["record_id"]
                updates["record_persisted"] = True
            except Exception as exc:
                warnings.append(f"learner record was not saved: {exc}")
                updates["record_id"] = None
                updates["record_persisted"] = False

        meta = dict(graph.get("meta") or {})
        meta["persisted"] = persisted
        if updates.get("record_id"):
            meta["record_id"] = updates["record_id"]
        meta["warnings"] = warnings
        updates["warnings"] = warnings
        updates["graph"] = {**graph, "meta": meta}
        return updates

    return persist


# ---------------------------------------------------------------------------
# Graph topology + facade
# ---------------------------------------------------------------------------
def _route_after_extract(state: QuestionState) -> str:
    return "__end__" if state.get("error") else "resolve"


def build_agent(
    *,
    llm_factory: Callable[[Tier], LLMCaller],
    repository: Neo4jKnowledgeGraphRepository,
    record_store: LearnerRecordStore | None = None,
    persist: bool = True,
    checkpointer=None,
):
    builder = StateGraph(QuestionState)
    builder.add_node("extract", build_extract(llm_factory))
    builder.add_node("resolve", build_resolve(repository))
    builder.add_node("expand", build_expand(repository))
    builder.add_node("consult_learner", build_consult_learner(record_store))
    builder.add_node("persist", build_persist(repository, record_store, enabled=persist))

    builder.add_edge(START, "extract")
    builder.add_conditional_edges(
        "extract",
        _route_after_extract,
        {"resolve": "resolve", "__end__": END},
    )
    builder.add_edge("resolve", "expand")
    builder.add_edge("expand", "consult_learner")
    builder.add_edge("consult_learner", "persist")
    builder.add_edge("persist", END)
    return builder.compile(checkpointer=checkpointer)


async def analyse_question(
    question_text: str,
    *,
    question_id: str | None = None,
    language: str = "auto",
    source: str = "manual",
    student_id: str | None = None,
    record_store: LearnerRecordStore | None = None,
    persist: bool = True,
    api_key: str | None = None,
    llm_factory: Callable[[Tier], LLMCaller] | None = None,
    repository: Neo4jKnowledgeGraphRepository | None = None,
) -> dict[str, Any]:
    """One-question MVP entry point used by the demo and tests."""
    text = (question_text or "").strip()
    if not text:
        return {
            "graph": None,
            "accepted": [],
            "unresolved": [],
            "persisted": False,
            "record_id": None,
            "record_persisted": False,
            "learner_context": None,
            "error": "question_text must not be blank",
            "warnings": [],
            "usage": {},
        }

    owned_repository = False
    if llm_factory is None:
        key = api_key or os.getenv("OPENROUTER_API_KEY")
        if not key:
            raise RuntimeError("Set OPENROUTER_API_KEY or pass llm_factory")
        llm_factory = make_llm_factory(key)
    if repository is None:
        repository = build_repository_from_env()
        owned_repository = True

    agent = build_agent(
        llm_factory=llm_factory,
        repository=repository,
        record_store=record_store,
        persist=persist,
    )
    state: QuestionState = {
        "question_text": text,
        "question_id": question_id or f"q-{uuid4()}",
        "language": language,
        "source": source,
        "student_id": student_id,
    }
    try:
        result = await agent.ainvoke(state, config={"run_name": "question_mvp"})
    finally:
        if owned_repository:
            await repository.close()

    return {
        "graph": result.get("graph"),
        "accepted": result.get("accepted") or [],
        "unresolved": result.get("unresolved") or [],
        "persisted": bool(result.get("persisted")),
        "record_id": result.get("record_id"),
        "record_persisted": bool(result.get("record_persisted")),
        "learner_context": result.get("learner_context"),
        "error": result.get("error"),
        "warnings": result.get("warnings") or [],
        "usage": result.get("usage") or {},
    }
