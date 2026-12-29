"""Factor Theorem demo: 3 questions -> Neo4j knowledge points + learner records.

    python -m local_develop_session_for_graphs.demo_factor_theorem --fresh

Offline rehearsal is the default: model replies are scripted, while Neo4j
retrieval, validation, persistence and learner-record reads/writes are real.
Add ``--live`` (with OPENROUTER_API_KEY) to use the real model.
"""

from __future__ import annotations

import argparse
import asyncio
import json
import os
from pathlib import Path

from dotenv import load_dotenv

from src.ai_agents.learner_records import build_learner_record_store_from_env
from src.ai_agents.question_knowledge_graph import (
    analyse_question,
    build_repository_from_env,
)

DEMOS = [
    (
        "ft-1-remainder",
        "Find the remainder when f(x) = x^3 - 2x^2 + 3x - 1 is divided by (x - 2).",
        [
            ("Remainder Theorem", "theorem", 0.65),
            ("Polynomial Division", "skill", 0.35),
        ],
    ),
    (
        "ft-2-factor",
        "Show that (x - 1) is a factor of f(x) = x^3 - 3x^2 + 2x, and hence factorise f(x) completely.",
        [
            ("Factor Theorem", "theorem", 0.6),
            ("Factorization", "skill", 0.4),
        ],
    ),
    (
        "ft-3-cubic",
        "Solve x^3 - 3x^2 - 4x + 12 = 0 by using the Factor Theorem and factorisation.",
        [
            ("Cubic Equation", "concept", 0.35),
            ("Factor Theorem", "theorem", 0.35),
            ("Factorization", "skill", 0.3),
        ],
    ),
]


class ScriptedCaller:
    """Offline stand-in for the one LLM call (extract)."""

    def __init__(self, value: dict):
        self.value = value

    async def __call__(self, messages, node_name, *, response_format, config=None):
        return self.value, {
            "node": node_name,
            "model": "scripted",
            "model_requested": "scripted",
            "response_format": response_format,
            "attempts": 1,
            "usage": {"prompt_tokens": 0, "completion_tokens": 0, "total_tokens": 0},
            "ok": True,
            "error": None,
        }


def _offline_factory(concepts):
    extraction = {
        "question_type": "Factor Theorem application",
        "concepts": [
            {"label": label, "kind": kind, "importance": importance}
            for label, kind, importance in concepts
        ],
        "reasoning": "Scripted rehearsal response.",
    }
    caller = ScriptedCaller(extraction)
    return lambda tier: caller


def _print_result(index: int, total: int, key: str, question: str, result: dict) -> None:
    print()
    print("-" * 78)
    print(f"[{index}/{total}] {key}")
    print(f"Q: {question}")
    graph = result.get("graph") or {}
    nodes = {node["id"]: node for node in graph.get("nodes", [])}
    accepted = result.get("accepted") or []
    print(f"\nAccepted knowledge points ({len(accepted)}):")
    for point in accepted:
        node = nodes.get(point["node_id"], {})
        print(
            f"  [+] {node.get('label') or point['label']} "
            f"[{node.get('kind', '?')}] weight={point['weight']:.2f} "
            f"confidence={point['confidence']:.2f} ({point['node_id']})"
        )
    for item in result.get("unresolved") or []:
        print(f"  ? unresolved: {item['label']} ({item['reason']})")
    if graph.get("edges"):
        print(f"Question graph edges: {len(graph['edges'])}")

    context = result.get("learner_context")
    if context:
        print(
            f"Prior learner records for {context['student_id']}: "
            f"records={context['total_records']} skills={context['skill_count']}"
        )
        for item in context.get("focus_skills") or []:
            print(
                f"  - already seen: {item['name']} "
                f"(seen={item['questions_seen']}, weight={item['total_weight']:.2f})"
            )
    print(
        f"Neo4j persisted: {result.get('persisted')} · "
        f"learner record: {result.get('record_id')}"
    )
    for warning in result.get("warnings") or []:
        print(f"  ! {warning}")
    if result.get("error"):
        print(f"  ERROR: {result['error']}")


async def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--live", action="store_true", help="use the real OpenRouter model")
    parser.add_argument("--no-persist", action="store_true")
    parser.add_argument("--student", default="demo-student-1")
    parser.add_argument("--fresh", action="store_true", help="clear this student's Neo4j records first")
    parser.add_argument("--out", default="demo_output/factor_theorem")
    args = parser.parse_args()
    load_dotenv()

    live = args.live
    if live and not os.getenv("OPENROUTER_API_KEY"):
        print("OPENROUTER_API_KEY is not set; staying in offline rehearsal mode.")
        live = False

    print("=" * 78)
    print("FACTOR THEOREM DEMO — question -> Neo4j knowledge points + learner records")
    print("=" * 78)
    print("Mode:", "LIVE model" if live else "offline rehearsal (model reply scripted; Neo4j real)")

    output_dir = Path(args.out)
    output_dir.mkdir(parents=True, exist_ok=True)
    repository = build_repository_from_env()
    record_store = build_learner_record_store_from_env()
    try:
        if args.fresh:
            await record_store.reset_student(args.student)
            print(f"Cleared existing Neo4j learner records for {args.student}.")
        for index, (key, question, concepts) in enumerate(DEMOS, start=1):
            result = await analyse_question(
                question,
                question_id=f"q-{key}",
                source="factor_theorem_demo",
                student_id=args.student,
                record_store=record_store,
                persist=not args.no_persist,
                llm_factory=None if live else _offline_factory(concepts),
                repository=repository,
            )
            _print_result(index, len(DEMOS), key, question, result)
            target = output_dir / f"{key}.json"
            target.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
            print(f"JSON: {target}")
    finally:
        await record_store.close()
        await repository.close()

    print()
    print("=" * 78)
    print("Neo4j Browser: http://127.0.0.1:7474")
    print("Chapter graph:")
    print(
        "MATCH (ch:Chapter {id:'ch-a-s4-factor-theorem'})-[c:COVERS]->(n:KnowledgeNode)\n"
        "RETURN c.order, n.name_en, labels(n), c.role ORDER BY c.order"
    )
    print("\nLearner records (student =", args.student + "):")
    print(
        f"MATCH (s:Student {{id:'{args.student}'}})-[l:LEARNING]->(k:KnowledgeNode)\n"
        "RETURN k.name_en, l.questions_seen, l.total_weight, l.last_question_id\n"
        "ORDER BY l.questions_seen DESC, k.name_en"
    )
    if args.no_persist:
        print("\n--no-persist was set: no Question or learner records were written.")


if __name__ == "__main__":
    asyncio.run(main())
