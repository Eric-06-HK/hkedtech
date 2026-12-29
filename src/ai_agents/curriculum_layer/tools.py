"""Curriculum-layer tools: Tool 1 read EDB curriculum, Tool 2 modify Neo4j."""

from __future__ import annotations

import importlib.util
import os
import re
import sys
from functools import lru_cache
from pathlib import Path
from typing import Any, Protocol

from neo4j import AsyncGraphDatabase

from .validator import UNIT_TYPES, VALID_EDGE_TYPES

ROOT = Path(__file__).resolve().parents[3]
SEED_DIR = ROOT / "scripts" / "neo4j"

UNIT_TYPE_ITEMS = [{"type": name} for name in UNIT_TYPES]

FACTOR_THEOREM_UNITS = {
    "lu-j-polynomials",
    "lu-j-factorization",
    "lu-s-polynomials",
}
FACTOR_THEOREM_CHAPTER = "ch-a-s4-factor-theorem"

@lru_cache(maxsize=1)
def _seed_module():
    if str(SEED_DIR) not in sys.path:
        sys.path.insert(0, str(SEED_DIR))
    spec = importlib.util.spec_from_file_location("edb_seed_data", SEED_DIR / "seed_data.py")
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Cannot load EDB seed data from {SEED_DIR}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _grade_levels() -> list[dict[str, Any]]:
    return [
        {"id": f"grade-s{form}", "label": f"S{form}", "form": form,
         "stage_id": "stage-junior" if form <= 3 else "stage-senior"}
        for form in range(1, 7)
    ]


TRACK_ORDER = {"compulsory": 0, "fln": 1, "m1": 2, "m2": 3}


def _normalise_seed(scope: str) -> dict[str, Any]:
    data = _seed_module()
    stages = [dict(stage) for stage in data.STAGES]
    strands = [dict(strand) for strand in data.STRANDS]

    if scope == "factor_theorem":
        selected_unit_ids = set(FACTOR_THEOREM_UNITS)
        selected_units = [unit for unit in data.UNITS if unit["id"] in selected_unit_ids]
    elif scope == "all":
        selected_units = list(data.UNITS)
    else:
        raise ValueError(f"Unknown curriculum scope: {scope!r}")

    # Present units in curriculum order: S1-S3 before S4-S6, then by track and
    # EDB sequence number. The raw seed concatenates demo units and extension
    # units, so declaration order is not curriculum order.
    selected_units.sort(
        key=lambda unit: (
            0 if unit.get("stage") == "junior" else 1,
            TRACK_ORDER.get(unit.get("track", "compulsory"), 99),
            unit.get("sequence", 999),
            unit.get("id", ""),
        )
    )

    units: list[dict[str, Any]] = []
    required_node_ids: set[str] = set()
    for raw in selected_units:
        unit_id = raw["id"]
        track = raw.get("track", "compulsory")
        objectives = []
        for raw_obj in raw["objectives"]:
            requires = [
                {"node_id": node_id, "role": role, "depth": depth}
                for node_id, role, depth in raw_obj["requires"]
            ]
            required_node_ids.update(item["node_id"] for item in requires)
            objectives.append({**raw_obj, "requires": requires})
        units.append(
            {
                **{key: value for key, value in raw.items() if key != "objectives"},
                "strand_id": data.STRAND_OF_UNIT[unit_id],
                "core": track == "compulsory",
                "objectives": objectives,
            }
        )

    if scope == "factor_theorem":
        node_ids = {
            node["id"]
            for node in data.KNOWLEDGE_NODES
            if node["ownerUnitId"] in {u["id"] for u in units}
        } | required_node_ids
        selected_nodes = [node for node in data.KNOWLEDGE_NODES if node["id"] in node_ids]
        selected_edges = [
            {"source": src, "target": dst, "type": rel, "props": props}
            for src, rel, dst, props in data.SEMANTIC_EDGES
            if src in node_ids and dst in node_ids
        ]
        selected_chapters = [
            chapter for chapter in data.CHAPTERS if chapter["id"] == FACTOR_THEOREM_CHAPTER
        ]
    else:
        node_ids = {node["id"] for node in data.KNOWLEDGE_NODES}
        selected_nodes = list(data.KNOWLEDGE_NODES)
        selected_edges = [
            {"source": src, "target": dst, "type": rel, "props": props}
            for src, rel, dst, props in data.SEMANTIC_EDGES
        ]
        selected_chapters = list(data.CHAPTERS)

    scheme_ids = {chapter["schemeId"] for chapter in selected_chapters}
    chapters = []
    for chapter in selected_chapters:
        chapters.append(
            {
                **{k: v for k, v in chapter.items() if k not in {"sections", "covers"}},
                "sections": list(chapter["sections"]),
                "covers": [
                    {
                        "node_id": node_id,
                        "role": role,
                        "depth": depth,
                        "order": order,
                        "sectionId": section_id,
                        "labelOverride": label,
                    }
                    for node_id, role, depth, order, section_id, label in chapter["covers"]
                ],
            }
        )
    schemes = [scheme for scheme in data.SCHEMES if scheme["id"] in scheme_ids]
    school_ids = {scheme["schoolId"] for scheme in schemes}
    schools = [school for school in data.SCHOOLS if school["id"] in school_ids]

    nodes = []
    for raw in selected_nodes:
        node = dict(raw)
        node["search_text"] = " ".join(
            [
                node.get("name_en", ""),
                node.get("name_zh", ""),
                " ".join(node.get("aliases") or []),
                node.get("summary", ""),
            ]
        )
        nodes.append(node)

    return {
        "source": "EDB 2017 curriculum guide (seed extract)",
        "scope": scope,
        "stages": stages,
        "strands": strands,
        "grades": _grade_levels(),
        "unit_types": UNIT_TYPE_ITEMS,
        "units": units,
        "knowledge_nodes": nodes,
        "semantic_edges": selected_edges,
        "chapters": chapters,
        "schemes": schemes,
        "schools": schools,
    }


def read_edb_curriculum(*, scope: str = "factor_theorem") -> dict[str, Any]:
    """Tool 1: read the EDB seed into a normalised, scope-filtered payload."""
    return _normalise_seed(scope)


def curriculum_digest(curriculum: dict[str, Any], max_units: int = 5) -> dict[str, Any]:
    """Compact view sent to the LLM; the validator sees the full payload."""
    units = curriculum.get("units") or []
    selected = units[: max(0, max_units)]
    return {
        "scope": curriculum.get("scope"),
        "unit_types": [item.get("type") for item in curriculum.get("unit_types", [])],
        "total_units": len(units),
        "units_in_digest": len(selected),
        "units": [
            {
                "id": unit.get("id"),
                "name_en": unit.get("name_en"),
                "stage": unit.get("stage"),
                "track": unit.get("track", "compulsory"),
                "sequence": unit.get("sequence"),
                "core": unit.get("core"),
                "objectives": [
                    {"id": o.get("id"), "statement_en": o.get("statement_en")}
                    for o in unit.get("objectives", [])
                ],
            }
            for unit in selected
        ],
        "knowledge_node_count": len(curriculum.get("knowledge_nodes") or []),
        "semantic_edge_count": len(curriculum.get("semantic_edges") or []),
    }


class CurriculumRepository(Protocol):
    async def apply_curriculum(self, payload: dict[str, Any]) -> dict[str, Any]: ...

    async def close(self) -> None: ...


class Neo4jCurriculumRepository:
    """Tool 2 backend: idempotent MERGE of validated curriculum records."""

    def __init__(self, uri: str, user: str = "", password: str = "", *, database: str | None = None):
        self._driver = AsyncGraphDatabase.driver(
            uri, auth=(user, password) if user else None
        )
        self._database = database

    async def close(self) -> None:
        await self._driver.close()

    async def _run(self, session, cypher: str, **params: Any) -> None:
        await (await session.run(cypher, **params)).consume()

    async def apply_curriculum(self, payload: dict[str, Any]) -> dict[str, Any]:
        """Idempotently upsert the validated payload (Tool 2)."""
        counts = {
            "stages": 0, "strands": 0, "units": 0, "objectives": 0,
            "knowledge_nodes": 0, "semantic_edges": 0, "chapters": 0,
        }
        for edge in payload.get("semantic_edges", []):
            rel = str(edge.get("type", ""))
            if rel not in VALID_EDGE_TYPES:
                raise ValueError(f"Unsupported semantic edge type: {rel!r}")

        async with self._driver.session(database=self._database) as session:
            # 1. Containers: Stage -> Strand.
            for stage in payload.get("stages", []):
                props = {k: v for k, v in stage.items() if k != "type"}
                await self._run(session, "MERGE (n:Stage {id: $id}) SET n += $props", id=props["id"], props=props)
                counts["stages"] += 1
            for strand in payload.get("strands", []):
                props = {k: v for k, v in strand.items() if k != "type"}
                await self._run(session, "MERGE (n:Strand {id: $id}) SET n += $props", id=props["id"], props=props)
                if strand.get("stage"):
                    await self._run(
                        session,
                        "MATCH (s:Stage {id: $stage_id}), (n:Strand {id: $id}) MERGE (s)-[:HAS_STRAND]->(n)",
                        stage_id=f"stage-{strand['stage']}", id=props["id"],
                    )
                counts["strands"] += 1

            # 2. KnowledgeNodes before units so REQUIRES can link to them.
            for node in payload.get("knowledge_nodes", []):
                labels = [
                    label for label in node.get("labels", ["KnowledgeNode"])
                    if re.match(r"^[A-Za-z][A-Za-z0-9_]*$", str(label))
                ]
                if "KnowledgeNode" not in labels:
                    labels.insert(0, "KnowledgeNode")
                props = {k: v for k, v in node.items() if k not in {"labels", "id", "type"}}
                label_clause = "".join(f":{label}" for label in labels)
                await self._run(
                    session,
                    f"MERGE (n:KnowledgeNode {{id: $id}}) SET n{label_clause} SET n += $props",
                    id=node["id"], props=props,
                )
                counts["knowledge_nodes"] += 1

            # 3. LearningUnit -> LearningObjective -> REQUIRES -> KnowledgeNode.
            for unit in payload.get("units", []):
                props = {
                    k: v for k, v in unit.items()
                    if k not in {"objectives", "stage_id", "strand_id", "grade_band",
                                 "strand_code", "core", "core_group"}
                }
                await self._run(session, "MERGE (n:LearningUnit {id: $id}) SET n += $props", id=unit["id"], props=props)
                if unit.get("strand_id"):
                    await self._run(
                        session,
                        "MATCH (s:Strand {id: $strand_id}), (u:LearningUnit {id: $id}) MERGE (s)-[:HAS_UNIT]->(u)",
                        strand_id=unit["strand_id"], id=unit["id"],
                    )
                for objective in unit.get("objectives", []):
                    obj_id = objective["id"]
                    obj_props = {k: v for k, v in objective.items() if k != "requires"}
                    await self._run(session, "MERGE (o:LearningObjective {id: $id}) SET o += $props", id=obj_id, props=obj_props)
                    await self._run(
                        session,
                        "MATCH (u:LearningUnit {id: $unit_id}), (o:LearningObjective {id: $obj_id}) "
                        "MERGE (u)-[:HAS_OBJECTIVE]->(o)",
                        unit_id=unit["id"], obj_id=obj_id,
                    )
                    for req in objective.get("requires", []):
                        await self._run(
                            session,
                            "MATCH (o:LearningObjective {id: $obj_id}), (k:KnowledgeNode {id: $node_id}) "
                            "MERGE (o)-[r:REQUIRES]->(k) SET r.role = $role, r.depth = $depth",
                            obj_id=obj_id,
                            node_id=req["node_id"],
                            role=req.get("role", "introduced"),
                            depth=req.get("depth", 2),
                        )
                    counts["objectives"] += 1
                counts["units"] += 1

            # 4. Semantic edges between KnowledgeNodes.
            for edge in payload.get("semantic_edges", []):
                rel = edge["type"]
                await self._run(
                    session,
                    "MATCH (a:KnowledgeNode {id: $source}), (b:KnowledgeNode {id: $target}) "
                    f"MERGE (a)-[r:{rel}]->(b) SET r += $props",
                    source=edge["source"], target=edge["target"],
                    props=edge.get("props") or {},
                )
                counts["semantic_edges"] += 1

            # 5. Appendix: School -> SchemeOfWork -> Chapter -> Section / COVERS.
            for school in payload.get("schools", []):
                await self._run(
                    session,
                    "MERGE (n:School {id: $id}) SET n += $props",
                    id=school["id"], props={k: v for k, v in school.items() if k != "id"},
                )
            for scheme in payload.get("schemes", []):
                await self._run(
                    session,
                    "MERGE (n:SchemeOfWork {id: $id}) SET n += $props",
                    id=scheme["id"], props={k: v for k, v in scheme.items() if k != "id"},
                )
                if scheme.get("schoolId"):
                    await self._run(
                        session,
                        "MATCH (school:School {id: $school}), (sow:SchemeOfWork {id: $id}) "
                        "MERGE (school)-[:RUNS_SCHEME]->(sow)",
                        school=scheme["schoolId"], id=scheme["id"],
                    )
            for chapter in payload.get("chapters", []):
                chapter_props = {
                    k: v for k, v in chapter.items()
                    if k not in {"sections", "covers"}
                }
                await self._run(session, "MERGE (ch:Chapter {id: $id}) SET ch += $props", id=chapter["id"], props=chapter_props)
                if chapter.get("schemeId"):
                    await self._run(
                        session,
                        "MATCH (sow:SchemeOfWork {id: $scheme}), (ch:Chapter {id: $id}) "
                        "MERGE (sow)-[:HAS_CHAPTER]->(ch)",
                        scheme=chapter["schemeId"], id=chapter["id"],
                    )
                for section in chapter.get("sections", []):
                    await self._run(
                        session,
                        "MERGE (sec:Section {id: $id}) SET sec += $props",
                        id=section["id"],
                        props={k: v for k, v in section.items() if k != "id"},
                    )
                    await self._run(
                        session,
                        "MATCH (ch:Chapter {id: $ch}), (sec:Section {id: $sec}) "
                        "MERGE (ch)-[:HAS_SECTION]->(sec)",
                        ch=chapter["id"], sec=section["id"],
                    )
                for cover in chapter.get("covers", []):
                    props = {
                        "role": cover.get("role", "introduced"),
                        "depth": cover.get("depth", 2),
                        "order": cover.get("order", 0),
                        "matchMethod": "manual",
                        "matchConfidence": 1.0,
                    }
                    if cover.get("sectionId"):
                        props["sectionId"] = cover["sectionId"]
                    if cover.get("labelOverride"):
                        props["labelOverride"] = cover["labelOverride"]
                    await self._run(
                        session,
                        "MATCH (ch:Chapter {id: $ch}), (n:KnowledgeNode {id: $node}) "
                        "MERGE (ch)-[c:COVERS]->(n) SET c += $props",
                        ch=chapter["id"], node=cover["node_id"], props=props,
                    )
                counts["chapters"] += 1

        return counts


def build_curriculum_repository_from_env() -> Neo4jCurriculumRepository:
    return Neo4jCurriculumRepository(
        os.getenv("NEO4J_URI", "bolt://127.0.0.1:7687"),
        os.getenv("NEO4J_USER", ""),
        os.getenv("NEO4J_PASSWORD", ""),
    )
