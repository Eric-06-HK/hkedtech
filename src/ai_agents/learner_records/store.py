"""Neo4j learner-record store (Skill, Student learning, Record).

Everything lives in Neo4j next to the knowledge graph — there is no SQL layer:

- **Skill**            an existing ``:KnowledgeNode`` accepted for the question
                       (one identity per knowledge point, no duplicate node)
- **Student learning** ``(:Student)-[:LEARNING {questions_seen, total_weight,
                       last_question_id, last_record_id, last_seen_at}]->(:KnowledgeNode)``
- **Record**           ``(:Record {id, question_id, ...})-[:INCLUDES {weight,
                       mode, confidence, reason}]->(:KnowledgeNode)`` linked by
                       ``(:Student)-[:HAS_RECORD]->(:Record)``

Connection settings are the same ``NEO4J_URI`` / ``NEO4J_USER`` /
``NEO4J_PASSWORD`` used by the knowledge graph.
"""

from __future__ import annotations

import json
import os
from datetime import datetime, timezone
from typing import Any, Protocol
from uuid import uuid4

from neo4j import AsyncGraphDatabase

DEFAULT_NEO4J_URI = "bolt://127.0.0.1:7687"


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="microseconds")


class LearnerRecordStore(Protocol):
    """Minimal surface the question agent needs."""

    async def read_learner_context(
        self,
        student_id: str,
        *,
        focus_node_ids: list[str] | None = None,
        recent_limit: int = 5,
        skill_limit: int = 100,
    ) -> dict[str, Any]: ...

    async def record_analysis(
        self,
        record: dict[str, Any],
        skills: list[dict[str, Any]],
    ) -> dict[str, Any]: ...

    async def close(self) -> None: ...


class Neo4jLearnerRecordStore:
    def __init__(
        self,
        uri: str = DEFAULT_NEO4J_URI,
        user: str = "",
        password: str = "",
        *,
        database: str | None = None,
    ):
        self._driver = AsyncGraphDatabase.driver(
            uri,
            auth=(user, password) if user else None,
            notifications_min_severity="OFF",
        )
        self._database = database

    async def close(self) -> None:
        await self._driver.close()

    # ------------------------------------------------------------------
    # Internal query helpers
    # ------------------------------------------------------------------
    async def _read(self, session, cypher: str, **params: Any) -> list[dict]:
        result = await session.run(cypher, **params)
        return [dict(record) async for record in result]

    async def _run(self, session, cypher: str, **params: Any) -> None:
        result = await session.run(cypher, **params)
        await result.consume()

    # ------------------------------------------------------------------
    # Read: Neo4j -> agent context
    # ------------------------------------------------------------------
    async def read_learner_context(
        self,
        student_id: str,
        *,
        focus_node_ids: list[str] | None = None,
        recent_limit: int = 5,
        skill_limit: int = 100,
    ) -> dict[str, Any]:
        student = (student_id or "").strip()
        if not student:
            raise ValueError("student_id must not be blank")
        recent_limit = max(0, int(recent_limit))
        skill_limit = max(1, int(skill_limit))
        focus_set = {node_id for node_id in (focus_node_ids or []) if node_id}

        async with self._driver.session(database=self._database) as session:
            skill_rows = await self._read(
                session,
                """
                MATCH (:Student {id: $student_id})-[l:LEARNING]->(k:KnowledgeNode)
                RETURN k.id AS skill_id,
                       coalesce(k.name_en, k.id) AS name,
                       k.name_zh AS name_zh,
                       [label IN labels(k) WHERE label <> 'KnowledgeNode'][0] AS kind,
                       k.introducedStage AS stage,
                       l.questions_seen AS questions_seen,
                       l.total_weight AS total_weight,
                       l.last_question_id AS last_question_id,
                       l.last_record_id AS last_record_id,
                       l.last_seen_at AS last_seen_at
                ORDER BY l.last_seen_at DESC, k.id ASC
                LIMIT $skill_limit
                """,
                student_id=student,
                skill_limit=skill_limit,
            )
            skills = [self._skill_payload(row) for row in skill_rows]
            focus_skills = [
                item for item in skills if item["skill_id"] in focus_set
            ]

            record_rows: list[dict] = []
            if recent_limit:
                record_rows = await self._read(
                    session,
                    """
                    MATCH (:Student {id: $student_id})-[:HAS_RECORD]->(r:Record)
                    RETURN r.id AS record_id,
                           r.question_id AS question_id,
                           r.student_id AS student_id,
                           r.question_text AS question_text,
                           r.language AS language,
                           r.source AS source,
                           r.question_type AS question_type,
                           r.warnings AS warnings,
                           r.unresolved_json AS unresolved_json,
                           r.persisted_neo4j AS persisted_neo4j,
                           r.created_at AS created_at
                    ORDER BY r.created_at DESC, r.id DESC
                    LIMIT $recent_limit
                    """,
                    student_id=student,
                    recent_limit=recent_limit,
                )

            record_ids = [row["record_id"] for row in record_rows]
            accepted_by_record: dict[str, list[dict]] = {
                record_id: [] for record_id in record_ids
            }
            if record_ids:
                accepted_rows = await self._read(
                    session,
                    """
                    MATCH (r:Record)-[i:INCLUDES]->(k:KnowledgeNode)
                    WHERE r.id IN $record_ids
                    RETURN r.id AS record_id,
                           k.id AS node_id,
                           coalesce(i.label, k.name_en, k.id) AS label,
                           i.weight AS weight,
                           i.mode AS mode,
                           i.confidence AS confidence,
                           i.reason AS reason
                    ORDER BY k.id
                    """,
                    record_ids=record_ids,
                )
                for row in accepted_rows:
                    accepted_by_record.setdefault(row["record_id"], []).append(
                        {
                            "node_id": row["node_id"],
                            "label": row["label"] or "",
                            "weight": float(row["weight"] or 0.0),
                            "mode": row["mode"] or "combined",
                            "confidence": float(row["confidence"] or 0.0),
                            "reason": row["reason"] or "",
                        }
                    )

            recent_records = [
                self._record_payload(row, accepted_by_record.get(row["record_id"], []))
                for row in record_rows
            ]

            totals = await self._read(
                session,
                """
                OPTIONAL MATCH (s:Student {id: $student_id})
                OPTIONAL MATCH (s)-[l:LEARNING]->(:KnowledgeNode)
                OPTIONAL MATCH (s)-[:HAS_RECORD]->(r:Record)
                RETURN count(DISTINCT l) AS skill_count,
                       count(DISTINCT r) AS total_records
                """,
                student_id=student,
            )
            total = totals[0] if totals else {}

        return {
            "student_id": student,
            "skills": skills,
            "focus_skills": focus_skills,
            "recent_records": recent_records,
            "total_records": int(total.get("total_records") or 0),
            "skill_count": int(total.get("skill_count") or 0),
        }

    # ------------------------------------------------------------------
    # Write: analysis -> Neo4j (Record + Student learning)
    # ------------------------------------------------------------------
    async def record_analysis(
        self,
        record: dict[str, Any],
        skills: list[dict[str, Any]],
    ) -> dict[str, Any]:
        question_id = str(record.get("question_id") or "").strip()
        question_text = str(record.get("question_text") or "")
        if not question_id:
            raise ValueError("record.question_id is required")
        if not question_text.strip():
            raise ValueError("record.question_text is required")

        student_id = str(record.get("student_id") or "").strip() or None
        record_id = str(record.get("record_id") or "").strip() or f"rec-{uuid4().hex}"
        now = utc_now()

        skill_rows: list[dict[str, Any]] = []
        seen: set[str] = set()
        for skill in skills or []:
            skill_id = str(skill.get("skill_id") or "").strip()
            if not skill_id or skill_id in seen:
                continue
            seen.add(skill_id)
            skill_rows.append(
                {
                    "skill_id": skill_id,
                    "label": str(skill.get("label") or skill.get("name") or skill_id),
                    "weight": float(skill.get("weight") or 0.0),
                    "mode": str(skill.get("mode") or "combined"),
                    "confidence": float(skill.get("confidence") or 0.0),
                    "reason": str(skill.get("reason") or ""),
                }
            )

        warnings = [str(item) for item in (record.get("warnings") or [])]
        unresolved_json = json.dumps(
            list(record.get("unresolved") or []), ensure_ascii=False
        )
        persisted_neo4j = bool(record.get("persisted_neo4j", False))

        async with self._driver.session(database=self._database) as session:
            await self._run(
                session,
                """
                MERGE (r:Record {id: $record_id})
                SET r.question_id = $question_id,
                    r.question_text = $question_text,
                    r.language = $language,
                    r.source = $source,
                    r.question_type = $question_type,
                    r.student_id = $student_id,
                    r.warnings = $warnings,
                    r.unresolved_json = $unresolved_json,
                    r.persisted_neo4j = $persisted_neo4j,
                    r.created_at = $created_at
                """,
                record_id=record_id,
                question_id=question_id,
                question_text=question_text,
                language=str(record.get("language") or "auto"),
                source=str(record.get("source") or "manual"),
                question_type=str(record.get("question_type") or ""),
                student_id=student_id,
                warnings=warnings,
                unresolved_json=unresolved_json,
                persisted_neo4j=persisted_neo4j,
                created_at=now,
            )

            # Attach the record to an existing Question when one was persisted.
            await self._run(
                session,
                """
                MATCH (q:Question {id: $question_id}), (r:Record {id: $record_id})
                MERGE (q)-[:HAS_RECORD]->(r)
                """,
                question_id=question_id,
                record_id=record_id,
            )

            if student_id:
                await self._run(
                    session,
                    """
                    MERGE (s:Student {id: $student_id})
                    ON CREATE SET s.created_at = $created_at
                    WITH s
                    MATCH (r:Record {id: $record_id})
                    MERGE (s)-[:HAS_RECORD]->(r)
                    """,
                    student_id=student_id,
                    record_id=record_id,
                    created_at=now,
                )

            if skill_rows:
                await self._run(
                    session,
                    """
                    MATCH (r:Record {id: $record_id})
                    UNWIND $skills AS skill
                    MATCH (k:KnowledgeNode {id: skill.skill_id})
                    MERGE (r)-[i:INCLUDES]->(k)
                    SET i.label = skill.label,
                        i.weight = skill.weight,
                        i.mode = skill.mode,
                        i.confidence = skill.confidence,
                        i.reason = skill.reason
                    """,
                    record_id=record_id,
                    skills=skill_rows,
                )

                if student_id:
                    await self._run(
                        session,
                        """
                        MERGE (s:Student {id: $student_id})
                        WITH s
                        UNWIND $skills AS skill
                        MATCH (k:KnowledgeNode {id: skill.skill_id})
                        MERGE (s)-[l:LEARNING]->(k)
                        ON CREATE SET
                            l.questions_seen = 1,
                            l.total_weight = skill.weight,
                            l.last_question_id = $question_id,
                            l.last_record_id = $record_id,
                            l.last_seen_at = $created_at
                        ON MATCH SET
                            l.questions_seen = l.questions_seen + 1,
                            l.total_weight = l.total_weight + skill.weight,
                            l.last_question_id = $question_id,
                            l.last_record_id = $record_id,
                            l.last_seen_at = $created_at
                        """,
                        student_id=student_id,
                        skills=skill_rows,
                        question_id=question_id,
                        record_id=record_id,
                        created_at=now,
                    )

        return {
            "record_id": record_id,
            "question_id": question_id,
            "student_id": student_id,
            "created_at": now,
            "skills_updated": len(skill_rows),
            "student_learning_updated": len(skill_rows) if student_id else 0,
        }

    async def reset_student(self, student_id: str) -> None:
        """Remove a student's learning links and records (used by demos/tests)."""
        student = (student_id or "").strip()
        if not student:
            raise ValueError("student_id must not be blank")
        async with self._driver.session(database=self._database) as session:
            await self._run(
                session,
                "MATCH (:Student {id: $student_id})-[l:LEARNING]->() DELETE l",
                student_id=student,
            )
            await self._run(
                session,
                "MATCH (:Student {id: $student_id})-[:HAS_RECORD]->(r:Record) "
                "DETACH DELETE r",
                student_id=student,
            )

    # ------------------------------------------------------------------
    # Row helpers
    # ------------------------------------------------------------------
    @staticmethod
    def _skill_payload(row: dict[str, Any]) -> dict[str, Any]:
        return {
            "skill_id": row["skill_id"],
            "name": row["name"] or row["skill_id"],
            "name_zh": row.get("name_zh"),
            "kind": row.get("kind"),
            "stage": row.get("stage"),
            "questions_seen": int(row.get("questions_seen") or 0),
            "total_weight": float(row.get("total_weight") or 0.0),
            "last_question_id": row.get("last_question_id"),
            "last_record_id": row.get("last_record_id"),
            "last_seen_at": row.get("last_seen_at"),
        }

    @staticmethod
    def _record_payload(
        row: dict[str, Any],
        accepted: list[dict[str, Any]],
    ) -> dict[str, Any]:
        return {
            "record_id": row["record_id"],
            "question_id": row["question_id"],
            "student_id": row.get("student_id"),
            "question_text": row.get("question_text") or "",
            "language": row.get("language") or "auto",
            "source": row.get("source") or "manual",
            "question_type": row.get("question_type") or "",
            "accepted": accepted,
            "unresolved": json.loads(row.get("unresolved_json") or "[]"),
            "warnings": list(row.get("warnings") or []),
            "persisted_neo4j": bool(row.get("persisted_neo4j")),
            "created_at": row.get("created_at") or "",
        }


def build_learner_record_store_from_env() -> Neo4jLearnerRecordStore:
    return Neo4jLearnerRecordStore(
        os.getenv("NEO4J_URI", DEFAULT_NEO4J_URI),
        os.getenv("NEO4J_USER", ""),
        os.getenv("NEO4J_PASSWORD", ""),
    )
