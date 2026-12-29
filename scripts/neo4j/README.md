# Local Neo4j — HK Mathematics Knowledge Graph

The Factor Theorem knowledge graph and learner records are loaded into a local
Neo4j instance:

| | |
|---|---|
| Bolt | `bolt://127.0.0.1:7687` |
| Browser | http://127.0.0.1:7474 |
| Auth | **disabled** (local development only) |
| Edition | Neo4j Community 2026.09.0 |
| Home | `.local/neo4j` (git-ignored) |

Neo4j Desktop 2 is installed on this machine, but it had no local DBMS (only a
remote Aura "Free instance"), and its cached Enterprise build asks for a
commercial/evaluation licence. Everything for this project therefore lives under
`D:\hkedtech\.local`: the Neo4j server, its data and a Java 21 runtime. Nothing
depends on the C: drive. The loader is edition-agnostic: point `NEO4J_URI` at a
Desktop-created local DBMS if you prefer that one.

## Start / stop

```powershell
scripts\neo4j\start.cmd
scripts\neo4j\stop.cmd
```

The `.cmd` wrappers call the PowerShell scripts with `-ExecutionPolicy Bypass`,
because the default Windows policy blocks `.ps1` files. You can also run
`powershell -ExecutionPolicy Bypass -File scripts\neo4j\start.ps1` directly.

`start.ps1` uses `.local/jre21` (copied into the project), so the instance does
not depend on Neo4j Desktop or on files under `C:`. The system Java 25 is not
used because Neo4j 2026.09 needs Java 21. Pass `-JavaHome` to override.

## Load

```powershell
# first load / full rebuild
python scripts/neo4j/seed.py --reset

# idempotent upsert after editing seed_data.py
python scripts/neo4j/seed.py
# NOTE: MERGE never deletes. If you remove an edge/node from seed_data.py,
# run with --reset to drop the stale data.

# schema only
python scripts/neo4j/seed.py --schema-only
```

Environment overrides: `NEO4J_URI`, `NEO4J_USER`, `NEO4J_PASSWORD`.
With auth disabled, leave the last two empty.

## What is loaded

Main graph:

- 2 stages, 6 stage-scoped strands (3 types × 2 stages)
- 87 EDB learning units: 31 junior, 18 senior compulsory + 1 Further Learning
  Unit, 20 Module 1, 17 Module 2
- 140 learning objectives and 272 knowledge nodes (concepts, criteria, theorems,
  formulas, skills, methods, representations, terms, worked examples,
  misconceptions)
- 358 `REQUIRES` edges (objective → knowledge) and 337 semantic edges in Neo4j
  (`PREREQUISITE_OF`, `USES`, `PROVES`, `COMBINES_WITH`, `PART_OF`, …). The seed
  declares 338; one duplicate `USES` edge merges on load.

Coverage notes:

- The two "Inquiry and Investigation" units are process-oriented and intentionally
  omitted from the knowledge graph.
- Modules 1 and 2 use `track: "m1"` / `"m2"`; all other units are `"compulsory"`.
  The Further Learning Unit uses `track: "fln"`.
- `sequence` is the official order inside a `(stage, track)` across strands
  (the curriculum-layer validator checks ascending order and duplicates per
  `(stage, track)`).

Appendix:

- 2 example schools, 4 schemes of work, 8 chapters, 21 sections
- 53 `COVERS` references; no knowledge is duplicated per school
- School A teaches congruence in S1 Ch.8; School B in S2 Ch.3
- Factor Theorem chapter `ch-a-s4-factor-theorem` (`S4 Ch.4 More about
  Polynomials: Factor Theorem`) under `sow-a-2026-s4` covers 7 main-graph nodes,
  including `kn-cubic-equation`

Assessment / learner demo:

- 8 question types, including `qt-combined-area-pythagoras` with three
  `ASSESSES {mode:"combined"}` edges (area + Pythagoras + quadratic)
- 1 class, 3 students, mastery on the congruence objectives
- Question analysis writes `:Question` / `ASSESSES` and learner records
  (`:Record` + `:LEARNING`) to the same Neo4j database (see below)

The unit catalogue is complete for the 2017 EDB learning content. The knowledge
web is deepest around the demo topics (congruence, similarity, Pythagoras,
trigonometry, quadratics) and uses 2-4 core nodes per remaining unit. Extend
`seed_data.py` / `seed_data_ext.py`; the loader validates every `REQUIRES`,
`COVERS` and `ASSESSES` reference before writing.

## Model reminders

- The question analysis agent (`src/ai_agents/question_knowledge_graph/`) reads
  this graph and writes `:Question` / `ASSESSES` plus learner records
  (`:Student -[:LEARNING]-> :KnowledgeNode`, `:Record -[:INCLUDES] ->
  :KnowledgeNode`) to Neo4j; run `python scripts/neo4j/seed.py --schema-only`
  once to add its constraint.
- `Grade` does not exist. Forms live only on `SchemeOfWork` / `Chapter`.
- `LearningObjective -[:REQUIRES]-> KnowledgeNode` is official coverage.
- `Chapter -[:COVERS]-> KnowledgeNode` is a **reference** from a school plan.
  Rendering a chapter reads node detail from the main graph.
- `COVERS.role` is `introduced | revisited | assumed | applied | extension`;
  `COVERS.labelOverride` keeps textbook wording without changing identity.
- `ASSESSES.mode` is `independent` or `combined`; use `combined` when one step
  needs several ideas together.
- `KnowledgeNode.search_text` backs the `kn_search` fulltext index used to resolve
  textbook points against the main graph.

## Neo4j learner records and curriculum layer

- **Neo4j learner store** (`src/ai_agents/learner_records/`): there is no SQL
  layer. `Neo4jLearnerRecordStore` uses the same Neo4j database:
  - **Skill** = the existing `:KnowledgeNode` accepted for the question;
  - **Student learning** = `(:Student)-[:LEARNING {questions_seen, total_weight,
    last_question_id, last_record_id, last_seen_at}]->(:KnowledgeNode)`;
  - **Record** = `(:Record {id, question_id, ...})-[:INCLUDES {weight, mode,
    confidence, reason}]->(:KnowledgeNode)` linked by
    `(:Student)-[:HAS_RECORD]->(:Record)`.
  The Factor Theorem demo uses `student_id=demo-student-1`; `--fresh` clears
  that student's `:LEARNING` links and `:Record` nodes before replaying 0 → 1 → 2.
- **Curriculum layer LangGraph** (`src/ai_agents/curriculum_layer/`): the graph
  lives in `graph.py` (State, prompts, nodes, topology), Tool 1/Tool 2 in
  `tools.py`, the six rules in `validator.py`. The LLM note is advisory; the
  deterministic validator checks every unit; Tool 2 writes only when validation
  passes. Start with `docs/HOW_TO_READ.md`. Run dry by default, or add
  `--apply` to write:

```powershell
python -m local_develop_session_for_graphs.manual_curriculum_layer
python -m local_develop_session_for_graphs.manual_curriculum_layer --scope all
python -m local_develop_session_for_graphs.manual_curriculum_layer --scope factor_theorem --apply
```

`--live` uses OpenRouter for the advisory review; without `OPENROUTER_API_KEY`
the CLI stays in scripted rehearsal mode (EDB read, validation and Neo4j writes
remain real).

## Queries

See `verify_queries.cypher`. Quick start:

```cypher
// whole graph (Browser will be slow above ~300 nodes)
MATCH (n) RETURN n LIMIT 100;

// one chapter, in teaching order
MATCH (ch:Chapter {id:'ch-a-s1-08'})-[c:COVERS]->(n:KnowledgeNode)
RETURN c.order, c.sectionId, n.name_en, c.role
ORDER BY c.order;

// what School A has learned by S1 term 2 chapter 8
MATCH (sow:SchemeOfWork {id:'sow-a-2026-s1'})-[:HAS_CHAPTER]->(ch:Chapter)
WHERE ch.term < 2 OR (ch.term = 2 AND ch.order <= 8)
MATCH (ch)-[:COVERS]->(n:KnowledgeNode)
RETURN DISTINCT n.name_en ORDER BY n.name_en;
```

## Rebuild from scratch

```powershell
scripts\neo4j\stop.cmd
Remove-Item .local/neo4j/data -Recurse -Force
scripts\neo4j\start.cmd
python scripts\neo4j\seed.py --reset
```

## Security

`dbms.security.auth_enabled=false` and the server listens on `127.0.0.1` only.
Do not expose this instance to a network. For shared/dev-server use, enable auth
and set a password before starting.
