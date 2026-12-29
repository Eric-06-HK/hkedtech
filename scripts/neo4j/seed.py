"""Load the HK secondary mathematics knowledge graph into a local Neo4j.

Usage (PowerShell):
    python scripts/neo4j/seed.py            # idempotent upsert
    python scripts/neo4j/seed.py --reset    # delete everything first
    python scripts/neo4j/seed.py --schema-only

Environment:
    NEO4J_URI       default bolt://127.0.0.1:7687
    NEO4J_USER      default empty (auth disabled)
    NEO4J_PASSWORD  default empty
"""

from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

from neo4j import GraphDatabase

sys.path.insert(0, str(Path(__file__).resolve().parent))
import seed_data as data  # noqa: E402

HERE = Path(__file__).resolve().parent


def read_schema() -> list[str]:
    text = (HERE / "schema.cypher").read_text(encoding="utf-8")
    statements = []
    for raw in text.split(";"):
        stmt = "\n".join(
            line for line in raw.splitlines() if not line.strip().startswith("//")
        ).strip()
        if stmt:
            statements.append(stmt)
    return statements


def connect(uri: str, user: str, password: str):
    auth = (user, password) if user else None
    return GraphDatabase.driver(uri, auth=auth)


def run(session, query: str, **params):
    return session.run(query, **params).consume()


def upsert_plain(session, label: str, props: dict, extra_query: str = ""):
    p = {k: v for k, v in props.items() if k != "labels"}
    query = f"MERGE (n:{label} {{id: $id}}) SET n += $props"
    if extra_query:
        query += "\n" + extra_query
    session.run(query, id=p["id"], props=p).consume()


def upsert_knowledge(session, node: dict):
    props = dict(node)
    labels = [label for label in props.pop("labels") if label != "KnowledgeNode"]
    props["search_text"] = " ".join(
        [
            props["name_en"],
            props["name_zh"],
            " ".join(props.get("aliases", [])),
            props.get("summary", ""),
        ]
    )
    set_labels = "".join(f":{label}" for label in labels)
    query = (
        "MERGE (n:KnowledgeNode {id: $id}) "
        f"SET n{set_labels} "
        "SET n += $props"
    )
    session.run(query, id=props["id"], props=props).consume()


def rel(session, src: str, rel_type: str, dst: str, props: dict | None = None):
    session.run(
        "MATCH (a {id: $src}), (b {id: $dst}) "
        f"MERGE (a)-[r:{rel_type}]->(b) "
        "SET r += $props",
        src=src,
        dst=dst,
        props=props or {},
    ).consume()


def clear(session):
    session.run("MATCH (n) DETACH DELETE n").consume()


def load(session, reset: bool = False):
    if reset:
        print("Resetting database (MATCH (n) DETACH DELETE n) ...")
        clear(session)

    errors = data.validate()
    if errors:
        print("Seed data validation failed:")
        for err in errors:
            print("  -", err)
        raise SystemExit(1)

    print("Creating constraints and indexes ...")
    for stmt in read_schema():
        session.run(stmt).consume()

    print("Loading stages and strands ...")
    for stage in data.STAGES:
        upsert_plain(session, "Stage", stage)
    for strand in data.STRANDS:
        upsert_plain(session, "Strand", strand)
    for stage in data.STAGES:
        for strand in data.STRANDS:
            if strand["stage"] == stage["id"].removeprefix("stage-"):
                rel(session, stage["id"], "HAS_STRAND", strand["id"])

    print("Loading knowledge nodes ...")
    for node in data.KNOWLEDGE_NODES:
        upsert_knowledge(session, node)

    print("Loading learning units and objectives ...")
    for unit in data.UNITS:
        upsert_plain(
            session,
            "LearningUnit",
            {k: v for k, v in unit.items() if k not in {"objectives", "strand"}},
        )
        rel(session, data.STRAND_OF_UNIT[unit["id"]], "HAS_UNIT", unit["id"])
        for objective in unit["objectives"]:
            upsert_plain(session, "LearningObjective", {
                k: v for k, v in objective.items() if k != "requires"
            })
            rel(session, unit["id"], "HAS_OBJECTIVE", objective["id"])
            for node_id, role, depth in objective["requires"]:
                rel(session, objective["id"], "REQUIRES", node_id,
                    {"role": role, "depth": depth})

    print("Loading semantic edges ...")
    for src, rel_type, dst, props in data.SEMANTIC_EDGES:
        rel(session, src, rel_type, dst, props)

    print("Loading appendix (schools, schemes, chapters, sections) ...")
    for school in data.SCHOOLS:
        upsert_plain(session, "School", school)
    for scheme in data.SCHEMES:
        upsert_plain(session, "SchemeOfWork", scheme)
        rel(session, scheme["schoolId"], "RUNS_SCHEME", scheme["id"])
    for chapter in data.CHAPTERS:
        upsert_plain(session, "Chapter", {
            k: v for k, v in chapter.items()
            if k not in {"sections", "covers"}
        })
        rel(session, chapter["schemeId"], "HAS_CHAPTER", chapter["id"])
        for section in chapter["sections"]:
            upsert_plain(session, "Section", section)
            rel(session, chapter["id"], "HAS_SECTION", section["id"])
        for node_id, role, depth, order, section_id, label in chapter["covers"]:
            props = {
                "role": role,
                "depth": depth,
                "order": order,
                "matchMethod": "manual",
                "matchConfidence": 1.0,
            }
            if section_id:
                props["sectionId"] = section_id
            if label:
                props["labelOverride"] = label
            rel(session, chapter["id"], "COVERS", node_id, props)

    print("Loading assessment facets ...")
    for facet, label in [
        (data.COGNITIVE_DEMANDS, "CognitiveDemand"),
        (data.ITEM_FORMATS, "ItemFormat"),
        (data.CONTEXT_TAGS, "ContextTag"),
        (data.ERROR_PATTERNS, "ErrorPattern"),
    ]:
        for item in facet:
            upsert_plain(session, label, item)

    for qt in data.QUESTION_TYPES:
        props = {k: v for k, v in qt.items()
                 if k not in {"assesses", "skill", "demand", "format", "context", "diagnoses"}}
        upsert_plain(session, "QuestionType", props)
        for node_id, weight, mode in qt["assesses"]:
            rel(session, qt["id"], "ASSESSES", node_id,
                {"weight": weight, "mode": mode, "required": True})
        if qt["skill"]:
            rel(session, qt["id"], "TARGETS_SKILL", qt["skill"])
        rel(session, qt["id"], "HAS_DEMAND", qt["demand"])
        rel(session, qt["id"], "HAS_FORMAT", qt["format"])
        rel(session, qt["id"], "HAS_CONTEXT", qt["context"])
        for misconception_id in qt["diagnoses"]:
            rel(session, qt["id"], "DIAGNOSES", misconception_id)

    for misconception_id, error_id in data.ERROR_LINKS:
        rel(session, misconception_id, "MANIFESTS_AS", error_id)

    print("Loading learner demo ...")
    for cls in data.CLASSES:
        upsert_plain(session, "Class", cls)
        rel(session, cls["id"], "USES_SCHEME", cls["schemeId"])
    for student in data.STUDENTS:
        upsert_plain(session, "Student", student)
        rel(session, student["id"], "ENROLLED_IN", data.CLASSES[0]["id"])
    for student_id, objective_id, score, evidence in data.MASTERY:
        rel(session, student_id, "HAS_MASTERY", objective_id, {
            "score": score,
            "confidence": 0.8,
            "evidenceCount": evidence,
            "updatedAt": "2026-11-10T00:00:00Z",
        })


def summary(session) -> None:
    rows = session.run(
        """
        MATCH (n)
        UNWIND labels(n) AS label
        RETURN label, count(*) AS count
        ORDER BY label
        """
    ).data()
    print("\nNode counts")
    for row in rows:
        print(f"  {row['label']:<20} {row['count']}")

    rels = session.run(
        "MATCH ()-[r]->() RETURN type(r) AS type, count(*) AS count ORDER BY type"
    ).data()
    print("\nRelationship counts")
    for row in rels:
        print(f"  {row['type']:<20} {row['count']}")


def verify(session) -> bool:
    semantic_types = (
        "PREREQUISITE_OF|USES|PROVES|COMBINES_WITH|PART_OF|GENERALISES|"
        "EQUIVALENT_TO|SPECIAL_CASE_OF|CONTRASTS_WITH|DEEPENS|REPRESENTED_BY|"
        "NAMED|ILLUSTRATED_BY|HAS_MISCONCEPTION"
    )
    no_semantic_edge = (
        "MATCH (n:KnowledgeNode) "
        f"WHERE NOT (n)-[:{semantic_types}]->() "
        f"AND NOT (n)<-[:{semantic_types}]-() "
        "RETURN count(n) AS c"
    )
    checks = [
        ("units without objectives",
         "MATCH (u:LearningUnit) WHERE NOT (u)-[:HAS_OBJECTIVE]->() RETURN count(u) AS c"),
        ("objectives without REQUIRES",
         "MATCH (o:LearningObjective) WHERE NOT (o)-[:REQUIRES]->() RETURN count(o) AS c"),
        ("knowledge nodes unreachable from an objective",
         "MATCH (n:KnowledgeNode) "
         "WHERE NOT (n)<-[:REQUIRES]-(:LearningObjective) "
         "  AND NOT (n)<-[:NAMED|ILLUSTRATED_BY|HAS_MISCONCEPTION]-(:KnowledgeNode) "
         "RETURN count(n) AS c"),
        ("knowledge nodes with no semantic edge", no_semantic_edge),
        ("chapters without COVERS",
         "MATCH (c:Chapter) WHERE NOT (c)-[:COVERS]->() RETURN count(c) AS c"),
    ]
    ok = True
    print("\nVerification")
    for name, query in checks:
        value = session.run(query).single()["c"]
        status = "OK " if value == 0 else "WARN"
        print(f"  [{status}] {name}: {value}")
        ok = ok and value == 0
    return ok


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--uri", default=os.getenv("NEO4J_URI", "bolt://127.0.0.1:7687"))
    parser.add_argument("--user", default=os.getenv("NEO4J_USER", ""))
    parser.add_argument("--password", default=os.getenv("NEO4J_PASSWORD", ""))
    parser.add_argument("--reset", action="store_true")
    parser.add_argument("--schema-only", action="store_true")
    args = parser.parse_args()

    driver = connect(args.uri, args.user, args.password)
    driver.verify_connectivity()
    with driver.session(database="neo4j") as session:
        if args.schema_only:
            for stmt in read_schema():
                session.run(stmt).consume()
            print("Schema applied.")
        else:
            load(session, reset=args.reset)
            summary(session)
            verify(session)
    driver.close()
    print("\nDone. Open http://127.0.0.1:7474 and run: MATCH (n) RETURN n LIMIT 100;")


if __name__ == "__main__":
    main()
