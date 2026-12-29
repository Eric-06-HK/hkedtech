"""MVP tests: curriculum layer + Factor Theorem question flow.

No network or model. The Neo4j learner-store smoke test runs only when the
local Neo4j and the seeded KnowledgeNodes are available.
"""

from __future__ import annotations

import copy
import unittest
from unittest.mock import patch
from uuid import uuid4

from ai_agents.curriculum_layer.agent import build_agent, run_curriculum_layer
from ai_agents.curriculum_layer.graph import parse_llm_review
from ai_agents.curriculum_layer.tools import curriculum_digest, read_edb_curriculum
from ai_agents.curriculum_layer.validator import validate_curriculum
from ai_agents.learner_records import Neo4jLearnerRecordStore, utc_now
from ai_agents.question_knowledge_graph.agent import analyse_question

ADVISORY = {"summary": "Every unit must be validated.", "concerns": []}


class FakeCaller:
    def __init__(self, reply=None, *, fail=False):
        self.reply = reply
        self.fail = fail
        self.calls = []

    async def __call__(self, messages, node_name, *, response_format, config=None):
        self.calls.append(node_name)
        meta = {
            "node": node_name,
            "model": "fake",
            "model_requested": "fake",
            "response_format": response_format,
            "attempts": 1,
            "usage": {"prompt_tokens": 1, "completion_tokens": 1, "total_tokens": 2},
            "ok": not self.fail,
            "error": "model offline" if self.fail else None,
        }
        return (None if self.fail else self.reply), meta


class FakeCurriculumRepository:
    def __init__(self, error=None):
        self.calls = []
        self.error = error

    async def apply_curriculum(self, payload):
        self.calls.append(payload)
        if self.error:
            raise self.error
        return {
            "stages": len(payload.get("stages", [])),
            "strands": len(payload.get("strands", [])),
            "units": len(payload.get("units", [])),
            "objectives": sum(len(u.get("objectives", [])) for u in payload.get("units", [])),
            "knowledge_nodes": len(payload.get("knowledge_nodes", [])),
            "semantic_edges": len(payload.get("semantic_edges", [])),
            "chapters": len(payload.get("chapters", [])),
        }

    async def close(self):
        pass


class CurriculumTests(unittest.IsolatedAsyncioTestCase):
    def test_validator_checks_every_unit(self):
        factor = validate_curriculum(read_edb_curriculum(scope="factor_theorem"))
        self.assertTrue(factor["ok"], factor["errors"])
        self.assertEqual(factor["unit_count"], 3)
        self.assertEqual(len(factor["units_checked"]), 3)

        full = validate_curriculum(read_edb_curriculum(scope="all"))
        self.assertTrue(full["ok"], full["errors"][:3])
        self.assertEqual(full["unit_count"], 87)
        self.assertEqual(len(full["units_checked"]), 87)
        self.assertEqual(full["type_counts"]["LearningUnit"], 87)
        self.assertEqual(full["type_counts"]["LearningObjective"], 140)

        digest = curriculum_digest(read_edb_curriculum(scope="all"), max_units=20)
        self.assertEqual(digest["total_units"], 87)
        self.assertEqual(len(digest["units"]), 20)

    def test_validator_catches_broken_core_order_and_objectives(self):
        base = read_edb_curriculum(scope="factor_theorem")

        broken = copy.deepcopy(base)
        broken["units"][0]["core"] = False
        self.assertFalse(validate_curriculum(broken)["ok"])

        reversed_units = copy.deepcopy(base)
        reversed_units["units"].reverse()
        errors = validate_curriculum(reversed_units)["errors"]
        self.assertTrue(any("ordered from S1-S3" in error for error in errors))

        empty = copy.deepcopy(base)
        empty["units"][0]["objectives"] = []
        errors = validate_curriculum(empty)["errors"]
        self.assertTrue(any("at least one LearningObjective" in error for error in errors))

    def test_llm_review_schema(self):
        review, errors = parse_llm_review({**ADVISORY, "unexpected": True})
        self.assertIsNone(review)
        self.assertTrue(errors)
        review, errors = parse_llm_review(ADVISORY)
        self.assertIsNotNone(review)
        self.assertFalse(errors)

    async def test_graph_reads_reviews_validates_then_writes(self):
        caller = FakeCaller(ADVISORY)
        repository = FakeCurriculumRepository()
        agent = build_agent(llm_factory=lambda tier: caller, repository=repository)

        result = await agent.ainvoke({"scope": "factor_theorem", "dry_run": False})

        self.assertTrue(result["validation"]["ok"])
        self.assertTrue(result["write_result"]["applied"])
        self.assertEqual(len(repository.calls), 1)
        self.assertEqual(len(repository.calls[0]["units"]), 3)
        messages = result["messages"]
        self.assertEqual(messages[2].tool_calls[0]["name"], "read_edb_curriculum")
        self.assertIn("Every unit validated: 3/3 passed", messages[5].content)
        self.assertEqual(messages[6].tool_calls[0]["name"], "write_curriculum_neo4j")
        self.assertEqual(messages[7].type, "tool")

    async def test_dry_run_writes_nothing(self):
        repository = FakeCurriculumRepository()
        agent = build_agent(llm_factory=lambda tier: FakeCaller(ADVISORY), repository=repository)
        result = await agent.ainvoke({"scope": "factor_theorem", "dry_run": True})
        self.assertTrue(result["validation"]["ok"])
        self.assertEqual(repository.calls, [])
        self.assertEqual(result["write_result"]["reason"], "dry_run")

    async def test_failed_validation_skips_tool_2(self):
        repository = FakeCurriculumRepository()
        agent = build_agent(llm_factory=lambda tier: FakeCaller(ADVISORY), repository=repository)
        failed = {
            "ok": False,
            "unit_count": 3,
            "objective_count": 0,
            "knowledge_node_count": 0,
            "semantic_edge_count": 0,
            "type_counts": {},
            "units_checked": [],
            "errors": ["broken core"],
            "warnings": [],
        }
        with patch("ai_agents.curriculum_layer.graph.validate_curriculum", return_value=failed):
            result = await agent.ainvoke({"scope": "factor_theorem", "dry_run": False})
        self.assertEqual(repository.calls, [])
        self.assertEqual(result["write_result"]["reason"], "validation_failed")
        self.assertIn("Neo4j was not modified", result["messages"][-1].content)

    async def test_llm_failure_falls_back_to_validator(self):
        repository = FakeCurriculumRepository()
        agent = build_agent(llm_factory=lambda tier: FakeCaller(fail=True), repository=repository)
        result = await agent.ainvoke({"scope": "factor_theorem", "dry_run": False})
        self.assertTrue(result["validation"]["ok"])
        self.assertTrue(result["write_result"]["applied"])
        self.assertTrue(any("LLM review failed" in w for w in result["warnings"]))

    async def test_facade_returns_compact_result(self):
        result = await run_curriculum_layer(
            scope="factor_theorem",
            dry_run=False,
            llm_factory=lambda tier: FakeCaller(ADVISORY),
            repository=FakeCurriculumRepository(),
        )
        self.assertTrue(result["write_result"]["applied"])
        self.assertEqual(result["curriculum_counts"]["units"], 3)
        self.assertEqual(result["messages"][0]["role"], "system")


# ---------------------------------------------------------------------------
# Question flow
# ---------------------------------------------------------------------------
CANDIDATE = {
    "id": "kn-pythagoras",
    "name_en": "Pythagoras' Theorem",
    "name_zh": "畢氏定理",
    "kind": "Theorem",
    "summary": "a² + b² = c²",
    "unit_en": "Pythagoras' Theorem",
    "stage": "junior",
    "score": 100.0,
}
NODE = {
    "id": "kn-pythagoras",
    "name_en": "Pythagoras' Theorem",
    "name_zh": "畢氏定理",
    "kind": "Theorem",
    "summary": "a² + b² = c²",
    "unit_en": "Pythagoras' Theorem",
    "unit_id": "lu-j-pythagoras",
    "stage": "junior",
    "objectives": [],
}
EXTRACTION = {
    "question_type": "right triangle",
    "concepts": [
        {"label": "Pythagoras' theorem", "kind": "theorem", "importance": 1.0}
    ],
    "reasoning": "",
}


class FakeQuestionRepository:
    def __init__(self):
        self.persisted = []

    async def search_knowledge(self, label, *, limit=5):
        return [CANDIDATE] if "pythagoras" in label.lower() else []

    async def subgraph(self, node_ids):
        nodes = {node_id: NODE for node_id in node_ids if node_id == NODE["id"]}
        return {"nodes": nodes, "edges": []}

    async def persist_question(self, question, points):
        self.persisted.append({"question": question, "points": points})
        return {"question_id": question["id"], "assessed": len(points)}


class MemoryLearnerStore:
    def __init__(self):
        self.records = []
        self.learning = {}
        self.skills = {}

    async def read_learner_context(
        self, student_id, *, focus_node_ids=None, recent_limit=5, skill_limit=100
    ):
        student = (student_id or "").strip()
        if not student:
            raise ValueError("student_id must not be blank")
        items = [
            {**self.skills[skill_id], **item}
            for (sid, skill_id), item in self.learning.items()
            if sid == student
        ]
        items.sort(key=lambda item: item["last_seen_at"], reverse=True)
        records = [r for r in self.records if r["student_id"] == student]
        focus = set(focus_node_ids or [])
        return {
            "student_id": student,
            "skills": items[:skill_limit],
            "focus_skills": [i for i in items[:skill_limit] if i["skill_id"] in focus],
            "recent_records": list(reversed(records))[: max(0, recent_limit)],
            "total_records": len(records),
            "skill_count": len(items),
        }

    async def record_analysis(self, record, skills):
        question_id = record["question_id"]
        record_id = record.get("record_id") or f"rec-{len(self.records) + 1}"
        now = utc_now()
        student = record.get("student_id")
        unique = {}
        for skill in skills:
            unique.setdefault(skill["skill_id"], skill)
        accepted = [
            {
                "node_id": sid,
                "label": skill.get("label") or sid,
                "weight": float(skill.get("weight") or 0),
                "mode": skill.get("mode") or "combined",
                "confidence": float(skill.get("confidence") or 0),
                "reason": skill.get("reason") or "",
            }
            for sid, skill in unique.items()
        ]
        self.records.append(
            {
                "record_id": record_id,
                "question_id": question_id,
                "student_id": student,
                "question_text": record.get("question_text", ""),
                "language": record.get("language", "auto"),
                "source": record.get("source", "manual"),
                "question_type": record.get("question_type", ""),
                "accepted": accepted,
                "unresolved": record.get("unresolved") or [],
                "warnings": record.get("warnings") or [],
                "persisted_neo4j": bool(record.get("persisted_neo4j")),
                "created_at": now,
            }
        )
        if student:
            for sid, skill in unique.items():
                self.skills[sid] = {
                    "skill_id": sid,
                    "name": skill.get("name") or skill.get("label") or sid,
                    "name_zh": skill.get("name_zh"),
                    "kind": skill.get("kind"),
                    "stage": skill.get("stage"),
                }
                key = (student, sid)
                weight = float(skill.get("weight") or 0)
                current = self.learning.get(key)
                if current is None:
                    self.learning[key] = {
                        "skill_id": sid,
                        "questions_seen": 1,
                        "total_weight": weight,
                        "last_question_id": question_id,
                        "last_record_id": record_id,
                        "last_seen_at": now,
                    }
                else:
                    current["questions_seen"] += 1
                    current["total_weight"] += weight
                    current["last_question_id"] = question_id
                    current["last_record_id"] = record_id
                    current["last_seen_at"] = now
        return {
            "record_id": record_id,
            "question_id": question_id,
            "student_id": student,
            "created_at": now,
            "skills_updated": len(unique),
            "student_learning_updated": len(unique) if student else 0,
        }

    async def close(self):
        pass


class QuestionTests(unittest.IsolatedAsyncioTestCase):
    async def test_question_consults_and_updates_learner_records(self):
        repository = FakeQuestionRepository()
        store = MemoryLearnerStore()
        for index in (1, 2):
            result = await analyse_question(
                "Find BC.",
                question_id=f"q-{index}",
                source="test",
                student_id="student-1",
                record_store=store,
                llm_factory=lambda tier: FakeCaller(EXTRACTION),
                repository=repository,
            )
            self.assertIsNone(result["error"])
            self.assertTrue(result["persisted"])
            self.assertTrue(result["record_persisted"])
            self.assertTrue(result["record_id"].startswith("rec-"))
            self.assertEqual(result["learner_context"]["total_records"], index - 1)
            self.assertEqual(result["accepted"][0]["node_id"], "kn-pythagoras")
            self.assertEqual(len(result["graph"]["nodes"]), 2)
            self.assertEqual(result["graph"]["edges"][0]["type"], "ASSESSES")

        final = await store.read_learner_context("student-1")
        self.assertEqual(final["total_records"], 2)
        self.assertEqual(final["skills"][0]["questions_seen"], 2)
        self.assertEqual(final["skills"][0]["total_weight"], 2.0)
        self.assertEqual(final["recent_records"][0]["record_id"], result["record_id"])

    async def test_persist_false_and_no_student(self):
        repository = FakeQuestionRepository()
        store = MemoryLearnerStore()
        read_only = await analyse_question(
            "Find BC.",
            student_id="student-1",
            persist=False,
            record_store=store,
            llm_factory=lambda tier: FakeCaller(EXTRACTION),
            repository=repository,
        )
        self.assertFalse(read_only["persisted"])
        self.assertFalse(read_only["record_persisted"])
        self.assertEqual(repository.persisted, [])
        self.assertEqual(store.records, [])

        anonymous = await analyse_question(
            "Find BC.",
            question_id="q-anon",
            record_store=store,
            llm_factory=lambda tier: FakeCaller(EXTRACTION),
            repository=repository,
        )
        self.assertTrue(anonymous["record_persisted"])
        self.assertIsNone(anonymous["learner_context"])
        self.assertIsNone(store.records[0]["student_id"])
        self.assertEqual(store.learning, {})

    async def test_unresolved_and_blank_and_model_error(self):
        repository = FakeQuestionRepository()
        unresolved = await analyse_question(
            "Find BC.",
            llm_factory=lambda tier: FakeCaller(
                {
                    "question_type": "x",
                    "concepts": [{"label": "Unknown topic", "kind": "concept", "importance": 1.0}],
                }
            ),
            repository=repository,
        )
        self.assertEqual(unresolved["accepted"], [])
        self.assertEqual(unresolved["unresolved"][0]["label"], "Unknown topic")
        self.assertTrue(unresolved["persisted"])

        blank = await analyse_question("   ")
        self.assertIn("must not be blank", blank["error"])

        failed = await analyse_question(
            "Find BC.",
            llm_factory=lambda tier: FakeCaller(fail=True),
            repository=FakeQuestionRepository(),
        )
        self.assertIn("model call failed", failed["error"])
        self.assertIsNone(failed["record_id"])


# ---------------------------------------------------------------------------
# Optional Neo4j smoke test (skips when the local Neo4j is not available)
# ---------------------------------------------------------------------------
class Neo4jLearnerStoreTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.store = Neo4jLearnerRecordStore()
        self._ready = False
        try:
            await self.store._driver.verify_connectivity()
        except Exception as exc:
            await self.store.close()
            self.skipTest(f"Neo4j not available: {exc}")
        async with self.store._driver.session() as session:
            row = await (
                await session.run(
                    "MATCH (k:KnowledgeNode {id: 'kn-factor-theorem'}) RETURN count(k) AS c"
                )
            ).single()
        if (row or {}).get("c", 0) == 0:
            await self.store.close()
            self.skipTest("Seed data not loaded; run scripts/neo4j/seed.py")
        self.student = f"test-mvp-{uuid4().hex[:10]}"
        self._ready = True

    async def asyncTearDown(self):
        if not self._ready:
            return
        await self.store.reset_student(self.student)
        async with self.store._driver.session() as session:
            await (
                await session.run(
                    "MATCH (s:Student {id: $id}) DETACH DELETE s", id=self.student
                )
            ).consume()
        await self.store.close()

    async def test_write_read_reset(self):
        saved = await self.store.record_analysis(
            {
                "record_id": "rec-mvp-test",
                "question_id": "q-mvp-test",
                "student_id": self.student,
                "question_text": "Show that (x - 1) is a factor ...",
                "language": "en",
                "source": "test",
                "question_type": "factor theorem",
                "unresolved": [],
                "warnings": [],
                "persisted_neo4j": True,
            },
            [
                {
                    "skill_id": "kn-factor-theorem",
                    "label": "Factor Theorem",
                    "weight": 1.0,
                    "mode": "combined",
                    "confidence": 1.0,
                    "reason": "required",
                }
            ],
        )
        self.assertEqual(saved["student_learning_updated"], 1)

        context = await self.store.read_learner_context(
            self.student, focus_node_ids=["kn-factor-theorem"]
        )
        self.assertEqual(context["total_records"], 1)
        self.assertEqual(context["skill_count"], 1)
        self.assertEqual(context["focus_skills"][0]["skill_id"], "kn-factor-theorem")
        self.assertEqual(context["focus_skills"][0]["questions_seen"], 1)
        self.assertEqual(context["recent_records"][0]["record_id"], "rec-mvp-test")

        await self.store.reset_student(self.student)
        cleared = await self.store.read_learner_context(self.student)
        self.assertEqual(cleared["total_records"], 0)
        self.assertEqual(cleared["skill_count"], 0)


if __name__ == "__main__":
    unittest.main()
