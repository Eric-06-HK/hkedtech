// HK Secondary Mathematics Knowledge Graph — schema
// Run against the local Neo4j instance (Community 2026.09+).

CREATE CONSTRAINT stage_id IF NOT EXISTS
FOR (n:Stage) REQUIRE n.id IS UNIQUE;

CREATE CONSTRAINT strand_id IF NOT EXISTS
FOR (n:Strand) REQUIRE n.id IS UNIQUE;

CREATE CONSTRAINT unit_id IF NOT EXISTS
FOR (n:LearningUnit) REQUIRE n.id IS UNIQUE;

CREATE CONSTRAINT objective_id IF NOT EXISTS
FOR (n:LearningObjective) REQUIRE n.id IS UNIQUE;

CREATE CONSTRAINT kn_id IF NOT EXISTS
FOR (n:KnowledgeNode) REQUIRE n.id IS UNIQUE;

CREATE CONSTRAINT school_id IF NOT EXISTS
FOR (n:School) REQUIRE n.id IS UNIQUE;

CREATE CONSTRAINT scheme_id IF NOT EXISTS
FOR (n:SchemeOfWork) REQUIRE n.id IS UNIQUE;

CREATE CONSTRAINT chapter_id IF NOT EXISTS
FOR (n:Chapter) REQUIRE n.id IS UNIQUE;

CREATE CONSTRAINT section_id IF NOT EXISTS
FOR (n:Section) REQUIRE n.id IS UNIQUE;

CREATE CONSTRAINT question_type_id IF NOT EXISTS
FOR (n:QuestionType) REQUIRE n.id IS UNIQUE;

// Concrete question items created by the question → main-graph agent.
CREATE CONSTRAINT question_id IF NOT EXISTS
FOR (n:Question) REQUIRE n.id IS UNIQUE;

CREATE CONSTRAINT class_id IF NOT EXISTS
FOR (n:Class) REQUIRE n.id IS UNIQUE;

CREATE CONSTRAINT student_id IF NOT EXISTS
FOR (n:Student) REQUIRE n.id IS UNIQUE;

CREATE INDEX kn_owner IF NOT EXISTS
FOR (n:KnowledgeNode) ON (n.ownerUnitId);

CREATE INDEX kn_name IF NOT EXISTS
FOR (n:KnowledgeNode) ON (n.name_en, n.name_zh);

CREATE INDEX unit_stage IF NOT EXISTS
FOR (n:LearningUnit) ON (n.stage, n.sequence);

CREATE INDEX chapter_order IF NOT EXISTS
FOR (n:Chapter) ON (n.schemeId, n.term, n.order);

CREATE FULLTEXT INDEX kn_search IF NOT EXISTS
FOR (n:KnowledgeNode) ON EACH [n.search_text];
