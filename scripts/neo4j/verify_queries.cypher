// Verification / demo queries for the local graph.
// Paste one query at a time into http://127.0.0.1:7474.

// 1. Graph size
MATCH (n)
UNWIND labels(n) AS label
RETURN label, count(*) AS nodes
ORDER BY nodes DESC;

// 2. A chapter graph in teaching order (main-graph detail, appendix order)
MATCH (ch:Chapter {id:'ch-a-s1-08'})-[c:COVERS]->(n:KnowledgeNode)
OPTIONAL MATCH (n)-[r]-(m:KnowledgeNode)
RETURN c.order AS chapterOrder,
       c.sectionId AS section,
       n.name_en AS knowledgePoint,
       c.role AS role,
       collect(DISTINCT {edge: type(r), other: m.name_en}) AS links
ORDER BY chapterOrder;

// 2b. Factor Theorem chapter (the one-chapter delivery)
MATCH (ch:Chapter {id:'ch-a-s4-factor-theorem'})-[c:COVERS]->(n:KnowledgeNode)
OPTIONAL MATCH (n)-[r]-(m:KnowledgeNode)
RETURN c.order AS chapterOrder,
       c.role AS role,
       n.id AS nodeId,
       n.name_en AS knowledgePoint,
       collect(DISTINCT {edge: type(r), other: m.name_en}) AS links
ORDER BY chapterOrder;

// 3. What a school has learned up to (term, order)
MATCH (sow:SchemeOfWork {id:'sow-a-2026-s1'})-[:HAS_CHAPTER]->(ch:Chapter)
WHERE ch.term < 2 OR (ch.term = 2 AND ch.order <= 8)
MATCH (ch)-[:COVERS]->(n:KnowledgeNode)
RETURN DISTINCT n.id, n.name_en, n.name_zh
ORDER BY n.name_en;

// 4. Is a question fair for this class at this point?
MATCH (qt:QuestionType {id:'qt-combined-area-pythagoras'})-[:ASSESSES]->(need:KnowledgeNode)
WITH qt, collect(DISTINCT need) AS need
MATCH (sow:SchemeOfWork {id:'sow-a-2026-s1'})-[:HAS_CHAPTER]->(ch:Chapter)
WHERE ch.term < 2 OR (ch.term = 2 AND ch.order <= 8)
MATCH (ch)-[:COVERS]->(taught:KnowledgeNode)
WITH qt, need, collect(DISTINCT taught) AS taught
RETURN qt.id,
       [n IN need | n.name_en] AS required,
       [n IN need WHERE n IN taught | n.name_en] AS available,
       all(n IN need WHERE n IN taught) AS inScope;

// 5. A question that combines formulas (simultaneous / multi-step)
MATCH (qt:QuestionType {id:'qt-combined-area-pythagoras'})-[a:ASSESSES]->(n:KnowledgeNode)
RETURN n.name_en AS part, a.weight AS weight, a.mode AS mode
ORDER BY weight DESC;

// 6. Same knowledge node taught by two schools in different forms
MATCH (sow:SchemeOfWork)-[:HAS_CHAPTER]->(ch:Chapter)-[:COVERS]->(n:KnowledgeNode {id:'kn-sss'})
RETURN sow.schoolId AS school, sow.form AS form,
       ch.name_en AS chapter, ch.term AS term, ch.order AS chapterOrder
ORDER BY school, form;

// 7. Resolve a textbook point into the main graph (search, then confirm)
CALL db.index.fulltext.queryNodes('kn_search', 'SSS', {limit: 10})
YIELD node, score
MATCH (node)<-[:REQUIRES]-(o:LearningObjective)<-[:HAS_OBJECTIVE]-(u:LearningUnit)
RETURN node.id, node.name_en, u.name_en AS unit, o.code AS objective, score
ORDER BY score DESC;

// 8. Coverage gaps
// 8a. knowledge nodes that no school chapter teaches
MATCH (n:KnowledgeNode)
WHERE NOT (n)<-[:COVERS]-(:Chapter)
RETURN n.id, n.name_en, n.ownerUnitId;

// 8b. chapters with no COVERS edges
MATCH (c:Chapter)
WHERE NOT (c)-[:COVERS]->()
RETURN c.id, c.name_en;

// 9. Curriculum coverage: units per stage / track
MATCH (u:LearningUnit)
RETURN u.stage AS stage, u.track AS track, count(*) AS units
ORDER BY stage, track;

// 10. Module 1 / Module 2 catalogue
MATCH (u:LearningUnit)
WHERE u.track IN ['m1', 'm2']
OPTIONAL MATCH (u)-[:HAS_OBJECTIVE]->(o)
RETURN u.track AS track, u.sequence AS seq, u.name_en AS unit, count(o) AS objectives
ORDER BY track, seq;

// 11. Progress: chapter mastery for a class (objectives reached through COVERS)
MATCH (ch:Chapter {id:'ch-a-s1-08'})-[:COVERS]->(n:KnowledgeNode)
      <-[:REQUIRES]-(o:LearningObjective)
MATCH (c:Class {id:'class-a-s1a'})<-[:ENROLLED_IN]-(s:Student)-[m:HAS_MASTERY]->(o)
RETURN o.id, o.code, avg(m.score) AS classMean, count(m) AS students
ORDER BY classMean;
