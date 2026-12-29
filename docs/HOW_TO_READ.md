# MVP code map (10-minute read)

Two flows, one chapter (Factor Theorem), one database (Neo4j).

- **Curriculum layer**: EDB curriculum → Tool 1 read → LLM review → Validator → Tool 2 write Neo4j.
- **Question flow**: question → model proposes labels → Neo4j resolves/writes → learner `:Record` + `:LEARNING` in Neo4j.

There is no SQL layer in this feature.

## 1. Curriculum layer (`src/ai_agents/curriculum_layer/`)

| Read | File | What it does |
|---|---|---|
| 1 | `graph.py` | The whole LangGraph and State Main trace: `read_tool → llm_run → validate_units → write_tool`. |
| 2 | `tools.py` | **Tool 1** `read_edb_curriculum()` reads `scripts/neo4j/seed_data.py`; **Tool 2** `Neo4jCurriculumRepository.apply_curriculum()` writes validated records to Neo4j. |
| 3 | `validator.py` | The six rules, checked for every unit without a model. |
| 4 | `agent.py` | `run_curriculum_layer()` wrapper. |

The six checks in `validate_curriculum()`:

1. **S1–S6 order** — grades S1..S6; junior units before senior; sequences ascend per `(stage, track)`.
2. **S1–S3 / S4–S6 Core** — compulsory track = `core=True`; M1/M2/FLN are extended.
3. **Two tools** — Tool 1 and Tool 2 live in `tools.py`; only `write_tool` calls Tool 2, after validation passes.
4. **LearningUnit + LearningObjective** — every unit has objectives; every objective requires real KnowledgeNodes.
5. **Unit types** — `Stage`, `Strand`, `Grade`, `LearningUnit`, `LearningObjective`.
6. **Every unit validated** — `units_checked` has one entry per unit; `ok` is true only when there are no errors.

Message trace (State Main) produced by `graph.py`:

1. `system`: "You are the curriculum-layer agent ..."
2. `human`: read request
3. `ai`: "You have two tools ..." + `read_edb_curriculum` tool call
4. `tool`: read summary
5. `ai`: advisory review of the first N units ("Every unit must be validated...")
6. `ai`: deterministic validation of **every** unit ("Every unit validated: 3/3 passed...")
7. `ai`: "Writing to Neo4j..." + `write_curriculum_neo4j` tool call (only if valid and `--apply`)
8. `tool`: Neo4j write counts

## 2. Question flow (`src/ai_agents/question_knowledge_graph/`)

| Read | File | What it does |
|---|---|---|
| 1 | `agent.py` | Graph `extract → resolve → expand → consult_learner → persist` and `analyse_question()`. |
| 2 | `repository.py` | Neo4j search (`search_knowledge`), subgraph projection (`subgraph`), `Question`/`ASSESSES` write (`persist_question`). |

- `extract`: one model call proposes knowledge labels, never node ids.
- `resolve`: maps each label to the best real `KnowledgeNode` from Neo4j; unmatched labels go to `unresolved`.
- `expand`: builds `{question, nodes, edges}` (Question → ASSESSES → KnowledgePoint + semantic edges).
- `consult_learner`: reads prior learning when `student_id` is given.
- `persist`: writes `Question`/`ASSESSES` plus `:Record`/`:LEARNING` to Neo4j.

Learner records are also in Neo4j (`src/ai_agents/learner_records/store.py`):

- **Skill** = existing `:KnowledgeNode` (no duplicate node).
- **Student learning** = `(:Student)-[:LEARNING {questions_seen, total_weight, ...}]->(:KnowledgeNode)`.
- **Record** = `(:Record {id, question_id, ...})-[:INCLUDES {weight, mode, ...}]->(:KnowledgeNode)`, linked by `(:Student)-[:HAS_RECORD]->(:Record)`.

## 3. Run it

```powershell
scripts\neo4j\start.cmd
python scripts\neo4j\seed.py

# curriculum layer: dry run then validated write
python -m local_develop_session_for_graphs.manual_curriculum_layer --scope factor_theorem
python -m local_develop_session_for_graphs.manual_curriculum_layer --scope factor_theorem --apply
python -m local_develop_session_for_graphs.manual_curriculum_layer --scope all

# Factor Theorem demo (offline rehearsal by default; --fresh resets demo-student-1)
python -m local_develop_session_for_graphs.demo_factor_theorem --fresh
```

`--live` on either script uses OpenRouter (`OPENROUTER_API_KEY`); without a key
the model reply is scripted. Neo4j reads/writes and the validator are always real.

## 4. Not part of the MVP

The existing teacher-assistant backend, Prisma/PostgreSQL app tables, HTTP
modules, tests, backups and `demo_output/` are unrelated to these two flows.
