# Neo4j learner records (Skill, Student learning, Record)

Everything is stored in the same Neo4j database as the knowledge graph; there
is no SQL database in this project.

| Concept | Neo4j representation |
|---|---|
| **Skill** | the existing `:KnowledgeNode` accepted for a question (no duplicate node) |
| **Student learning** | `(:Student)-[:LEARNING {questions_seen, total_weight, last_question_id, last_record_id, last_seen_at}]->(:KnowledgeNode)` |
| **Record** | `(:Record {id, question_id, question_text, ...})-[:INCLUDES {weight, mode, confidence, reason}]->(:KnowledgeNode)` |
| Student's records | `(:Student)-[:HAS_RECORD]->(:Record)` |

`:LEARNING` tracks exposure, not correctness/mastery. Scripts use
`Neo4jLearnerRecordStore` directly or `build_learner_record_store_from_env()`.

Connection settings: `NEO4J_URI`, `NEO4J_USER`, `NEO4J_PASSWORD` (same as the
knowledge graph). `reset_student(student_id)` clears one student's learning
links and records for the demo/tests.
