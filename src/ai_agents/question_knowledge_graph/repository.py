"""Neo4j access for the question flow: search, project, write.

The main graph stays the source of truth. The agent only reads KnowledgeNodes
and writes the assessment layer (`Question -[:ASSESSES]-> KnowledgeNode`).
"""

from __future__ import annotations

import os
import re
from typing import Any

from neo4j import AsyncGraphDatabase
from neo4j.exceptions import Neo4jError

DEFAULT_NEO4J_URI = "bolt://127.0.0.1:7687"

SEMANTIC_EDGE_TYPES = [
    "PREREQUISITE_OF", "PROVES", "PART_OF", "DERIVES_FROM", "USES",
    "COMBINES_WITH", "GENERALISES", "SPECIAL_CASE_OF", "EQUIVALENT_TO",
    "DEEPENS", "CONTRASTS_WITH", "APPLIES_TO", "REPRESENTED_BY",
    "ILLUSTRATED_BY", "HAS_MISCONCEPTION", "NAMED",
]
SYMMETRIC_EDGE_TYPES = {"COMBINES_WITH", "EQUIVALENT_TO", "CONTRASTS_WITH"}

_LUCENE_SPECIALS = re.compile(r'[+\-&|!(){}\[\]^"~*?:\\/]')
_WORD = re.compile(r"[^\w\u4e00-\u9fff]+", re.UNICODE)
_STOPWORDS = {
    "a", "an", "the", "of", "and", "or", "in", "on", "for", "to", "with",
    "by", "is", "are", "be", "as", "at", "from", "into", "using", "use",
}


def normalise_label(text: str) -> str:
    return _WORD.sub(" ", text.casefold()).strip()


def lucene_query(text: str) -> str:
    cleaned = _LUCENE_SPECIALS.sub(" ", text)
    return " ".join(token for token in cleaned.split() if len(token) >= 2)


def tokens(text: str) -> set[str]:
    return {
        token for token in normalise_label(text).split()
        if len(token) >= 2 and token not in _STOPWORDS
    }


def token_overlap(label: str, node: dict) -> float:
    wanted = tokens(label)
    if not wanted:
        return 0.0
    haystack = " ".join(
        [
            node.get("name_en") or "",
            node.get("name_zh") or "",
            node.get("summary") or "",
            node.get("search_text") or "",
            *(node.get("aliases") or []),
        ]
    )
    return len(wanted & tokens(haystack)) / len(wanted)


def _kind_from_labels(labels: list[str]) -> str:
    for label in labels:
        if label != "KnowledgeNode":
            return label
    return "Knowledge"


def _dedupe_edges(rows: list[dict]) -> list[dict]:
    seen: set[tuple[str, str, str]] = set()
    edges: list[dict] = []
    for row in rows:
        source, target, rel = row["source"], row["target"], row["type"]
        if rel in SYMMETRIC_EDGE_TYPES:
            source, target = sorted((source, target))
        key = (rel, source, target)
        if key in seen:
            continue
        seen.add(key)
        edges.append(
            {
                "source": row["source"],
                "target": row["target"],
                "type": rel,
                "in_question": True,
            }
        )
    return edges


class Neo4jKnowledgeGraphRepository:
    def __init__(
        self,
        uri: str = DEFAULT_NEO4J_URI,
        user: str = "",
        password: str = "",
        *,
        database: str | None = None,
    ):
        self._driver = AsyncGraphDatabase.driver(
            uri, auth=(user, password) if user else None
        )
        self._database = database

    async def close(self) -> None:
        await self._driver.close()

    async def _read(self, cypher: str, **params: Any) -> list[dict]:
        async with self._driver.session(database=self._database) as session:
            result = await session.run(cypher, **params)
            return [dict(record) async for record in result]

    # ------------------------------------------------------------------
    # Read: search + hydrate
    # ------------------------------------------------------------------
    async def _hydrate(self, node_ids: list[str]) -> dict[str, dict]:
        if not node_ids:
            return {}
        records = await self._read(
            """
            MATCH (n:KnowledgeNode) WHERE n.id IN $ids
            OPTIONAL MATCH (n)<-[:REQUIRES]-(o:LearningObjective)
                          <-[:HAS_OBJECTIVE]-(u:LearningUnit)
            WITH n,
                 collect(DISTINCT u.id)[0] AS unit_id,
                 collect(DISTINCT u.name_en)[0] AS unit_en,
                 collect(DISTINCT u.name_zh)[0] AS unit_zh,
                 collect(DISTINCT o.statement_en)[0..3] AS objectives
            RETURN n.id AS id,
                   n.name_en AS name_en,
                   n.name_zh AS name_zh,
                   n.summary AS summary,
                   n.aliases AS aliases,
                   n.search_text AS search_text,
                   n.ownerUnitId AS owner_unit_id,
                   n.introducedStage AS stage,
                   n.depth AS depth,
                   labels(n) AS labels,
                   unit_id, unit_en, unit_zh, objectives
            """,
            ids=node_ids,
        )
        hydrated: dict[str, dict] = {}
        for record in records:
            item = dict(record)
            item["kind"] = _kind_from_labels(item.pop("labels", []))
            hydrated[item["id"]] = item
        return hydrated

    async def search_knowledge(self, label: str, *, limit: int = 5) -> list[dict]:
        """Exact name/alias hits plus the ``kn_search`` full-text index."""
        raw = label.strip()
        if not raw:
            return []
        folded = raw.casefold()
        normalised = normalise_label(raw)
        scores: dict[str, float] = {}

        try:
            for row in await self._read(
                """
                MATCH (n:KnowledgeNode)
                WHERE toLower(n.name_en) = $folded
                   OR n.name_zh = $raw
                   OR any(a IN coalesce(n.aliases, []) WHERE toLower(a) = $folded)
                RETURN n.id AS id
                LIMIT $limit
                """,
                folded=folded,
                raw=raw,
                limit=limit * 2,
            ):
                scores[row["id"]] = 100.0
        except Neo4jError:
            pass

        query = lucene_query(raw)
        if query:
            try:
                for row in await self._read(
                    """
                    CALL db.index.fulltext.queryNodes('kn_search', $search_query, {limit: $limit})
                    YIELD node, score
                    RETURN node.id AS id, score
                    """,
                    search_query=query,
                    limit=limit * 3,
                ):
                    bm25 = max(0.0, min(float(row["score"]), 20.0))
                    scores[row["id"]] = max(scores.get(row["id"], 0.0), 30.0 + bm25)
            except Neo4jError:
                pass  # missing index: exact hits still work

        if not scores:
            return []

        ranked = sorted(scores, key=lambda node_id: scores[node_id], reverse=True)
        details = await self._hydrate(ranked[: limit * 2])
        results: list[dict] = []
        for node_id in ranked:
            node = details.get(node_id)
            if node is None:
                continue
            node = dict(node)
            node["score"] = round(scores[node_id], 3)
            names = {
                normalise_label(node.get("name_en") or ""),
                normalise_label(node.get("name_zh") or ""),
                *(normalise_label(alias) for alias in (node.get("aliases") or [])),
            }
            if normalised and normalised in names:
                node["score"] = 100.0
            else:
                overlap = token_overlap(raw, node)
                if overlap:
                    node["score"] = round(min(node["score"] + 20.0 * overlap, 99.0), 3)
            results.append(node)

        results.sort(key=lambda item: item["score"], reverse=True)
        return results[:limit]

    async def subgraph(self, node_ids: list[str]) -> dict:
        """Accepted nodes plus semantic edges whose two ends are both accepted."""
        if not node_ids:
            return {"nodes": {}, "edges": []}
        nodes = await self._hydrate(node_ids)
        rows = await self._read(
            """
            MATCH (a:KnowledgeNode)-[r]->(b:KnowledgeNode)
            WHERE a.id IN $ids AND b.id IN $ids AND type(r) IN $types
            RETURN a.id AS source, b.id AS target, type(r) AS type
            """,
            ids=node_ids,
            types=SEMANTIC_EDGE_TYPES,
        )
        return {"nodes": nodes, "edges": _dedupe_edges(rows)}

    # ------------------------------------------------------------------
    # Write: assessment layer only
    # ------------------------------------------------------------------
    async def persist_question(self, question: dict, points: list[dict]) -> dict:
        async with self._driver.session(database=self._database) as session:
            result = await session.run(
                """
                MERGE (q:Question {id: $id})
                SET q.text = $text,
                    q.language = $language,
                    q.questionType = $question_type,
                    q.source = $source,
                    q.createdAt = coalesce(q.createdAt, datetime()),
                    q.updatedAt = datetime()
                WITH q
                OPTIONAL MATCH (q)-[old:ASSESSES]->()
                DELETE old
                """,
                id=question["id"],
                text=question.get("text", ""),
                language=question.get("language", "auto"),
                question_type=question.get("question_type", ""),
                source=question.get("source", "manual"),
            )
            await result.consume()

            if points:
                result = await session.run(
                    """
                    MATCH (q:Question {id: $id})
                    UNWIND $points AS point
                    MATCH (n:KnowledgeNode {id: point.node_id})
                    MERGE (q)-[a:ASSESSES]->(n)
                    SET a.weight = point.weight,
                        a.mode = point.mode,
                        a.required = true,
                        a.confidence = point.confidence
                    """,
                    id=question["id"],
                    points=[
                        {
                            "node_id": point["node_id"],
                            "weight": float(point.get("weight", 0.0)),
                            "mode": point.get("mode", "combined"),
                            "confidence": float(point.get("confidence", 0.0)),
                        }
                        for point in points
                    ],
                )
                await result.consume()

        return {"question_id": question["id"], "assessed": len(points)}


def build_repository_from_env() -> Neo4jKnowledgeGraphRepository:
    return Neo4jKnowledgeGraphRepository(
        os.getenv("NEO4J_URI", DEFAULT_NEO4J_URI),
        os.getenv("NEO4J_USER", ""),
        os.getenv("NEO4J_PASSWORD", ""),
    )
