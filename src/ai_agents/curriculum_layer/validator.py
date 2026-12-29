"""Deterministic validator for the curriculum layer.

Rules checked here without any model:

  1. order S1-S6 (grades, junior before senior, ascending EDB sequence)
  2. S1-S3 Core / S4-S6 Core (compulsory track = Core; M1/M2/FLN are extended)
  3. Tools: Tool 1 reads, Tool 2 writes — enforced by the graph, not here
  4. LearningUnit + LearningObjective
  5. unit types: Stage, Strand, Grade, LearningUnit, LearningObjective
  6. every unit validated (`units_checked` has one entry per unit)
"""

from __future__ import annotations

from collections import Counter
from typing import Any

VALID_STAGES = {"junior", "senior"}
STAGE_RANK = {"junior": 0, "senior": 1}
STAGE_FORMS = {"junior": {1, 2, 3}, "senior": {4, 5, 6}}
VALID_TRACKS = {"compulsory", "m1", "m2", "fln"}
VALID_REQUIRE_ROLES = {"introduced", "applied", "assumed"}
UNIT_TYPES = ["Stage", "Strand", "Grade", "LearningUnit", "LearningObjective"]
VALID_EDGE_TYPES = {
    "PREREQUISITE_OF", "DERIVES_FROM", "USES", "PROVES", "COMBINES_WITH",
    "PART_OF", "GENERALISES", "SPECIAL_CASE_OF", "EQUIVALENT_TO", "DEEPENS",
    "CONTRASTS_WITH", "APPLIES_TO", "REPRESENTED_BY", "ILLUSTRATED_BY",
    "HAS_MISCONCEPTION", "NAMED",
}


def _require_unique(kind: str, ids: list[str], errors: list[str]) -> None:
    for item_id, count in Counter(ids).items():
        if count > 1:
            errors.append(f"duplicate {kind} id: {item_id}")
    if any(not item_id for item_id in ids):
        errors.append(f"{kind} id must not be blank")


def _validate_unit(
    unit: dict[str, Any],
    *,
    stages: dict[str, dict],
    strands: dict[str, dict],
    nodes: dict[str, dict],
) -> tuple[dict[str, Any], list[str]]:
    errors: list[str] = []
    unit_id = unit.get("id") or "<missing-id>"
    stage = unit.get("stage")
    track = unit.get("track", "compulsory")

    if not unit.get("name_en"):
        errors.append("missing name_en")
    if stage not in VALID_STAGES:
        errors.append(f"invalid stage {stage!r}")
    if track not in VALID_TRACKS:
        errors.append(f"invalid track {track!r}")

    # Rule 2: compulsory track = Core; M1/M2/FLN are extended.
    expected_core = track == "compulsory"
    if bool(unit.get("core")) != expected_core:
        errors.append(
            f"core must be {expected_core} for track {track!r} "
            "(S1-S3 and S4-S6 Compulsory are Core)"
        )

    stage_id = f"stage-{stage}"
    if stage in VALID_STAGES and stages and stage_id not in stages:
        errors.append(f"stage {stage_id} is missing from stages")

    grade = unit.get("grade")
    if grade is not None:
        form = grade.get("form") if isinstance(grade, dict) else grade
        if stage in STAGE_FORMS and form not in STAGE_FORMS[stage]:
            errors.append(f"grade/form {form!r} is outside {stage} S1-S6 range")

    strand_id = unit.get("strand_id")
    if strands:
        if not strand_id or strand_id not in strands:
            errors.append(f"unknown strand_id {strand_id!r}")
        elif strands[strand_id].get("stage") not in (None, stage):
            errors.append(
                f"strand {strand_id} belongs to {strands[strand_id].get('stage')}, not {stage}"
            )

    # Rule 4: every LearningUnit has LearningObjectives that require nodes.
    objectives = unit.get("objectives") or []
    if not objectives:
        errors.append("unit must have at least one LearningObjective")
    for objective in objectives:
        obj_id = objective.get("id") or "<missing-id>"
        if not objective.get("code"):
            errors.append(f"{obj_id}: missing code")
        if not objective.get("statement_en"):
            errors.append(f"{obj_id}: missing statement_en")
        if not objective.get("verb"):
            errors.append(f"{obj_id}: missing verb")
        requires = objective.get("requires") or []
        if not requires:
            errors.append(f"{obj_id}: must require at least one KnowledgeNode")
        for req in requires:
            node_id = req.get("node_id")
            if nodes and node_id not in nodes:
                errors.append(f"{obj_id}: REQUIRES unknown KnowledgeNode {node_id!r}")
            if req.get("role") not in (None, *VALID_REQUIRE_ROLES):
                errors.append(f"{obj_id}: invalid REQUIRES role {req.get('role')!r}")
            depth = req.get("depth")
            if depth is not None and not (isinstance(depth, int) and 1 <= depth <= 3):
                errors.append(f"{obj_id}: REQUIRES depth must be 1..3")

    checked = {
        "unit_id": unit_id,
        "code": unit.get("code"),
        "name_en": unit.get("name_en"),
        "stage": stage,
        "track": track,
        "core": bool(unit.get("core")),
        "sequence": unit.get("sequence"),
        "objectives": len(objectives),
        "knowledge_nodes_required": sorted(
            {
                req.get("node_id")
                for objective in objectives
                for req in (objective.get("requires") or [])
                if req.get("node_id")
            }
        ),
        "ok": not errors,
        "errors": errors,
    }
    return checked, errors


def validate_curriculum(curriculum: dict[str, Any]) -> dict[str, Any]:
    errors: list[str] = []
    warnings: list[str] = []

    stages = curriculum.get("stages") or []
    strands = curriculum.get("strands") or []
    grades = curriculum.get("grades") or []
    unit_types = curriculum.get("unit_types") or []
    units = curriculum.get("units") or []
    nodes = curriculum.get("knowledge_nodes") or []
    edges = curriculum.get("semantic_edges") or []
    chapters = curriculum.get("chapters") or []

    stage_by_id = {s.get("id"): s for s in stages if s.get("id")}
    strand_by_id = {s.get("id"): s for s in strands if s.get("id")}
    node_by_id = {n.get("id"): n for n in nodes if n.get("id")}
    unit_by_id = {u.get("id"): u for u in units if u.get("id")}

    # Rule 1: S1 -> S6 order.
    grade_labels = [g.get("label") for g in grades]
    if grades and grade_labels != ["S1", "S2", "S3", "S4", "S5", "S6"]:
        errors.append(f"grade order must be S1..S6, got {grade_labels!r}")
    for stage_id, stage in stage_by_id.items():
        forms = stage.get("forms")
        if forms is not None and (
            not isinstance(forms, list)
            or not forms
            or forms != list(range(min(forms), max(forms) + 1))
        ):
            errors.append(f"{stage_id} forms must be a contiguous non-empty list")
    if units:
        ranks = [STAGE_RANK.get(u.get("stage"), -1) for u in units]
        if any(rank < 0 for rank in ranks):
            errors.append("every unit must have stage junior or senior")
        elif ranks != sorted(ranks):
            errors.append("units must be ordered from S1-S3 (junior) before S4-S6 (senior)")

    # Rule 5: the five unit types are present.
    if unit_types:
        labels = [item.get("type") for item in unit_types]
        if labels != UNIT_TYPES:
            errors.append(f"unit types must be {UNIT_TYPES}, got {labels!r}")

    _require_unique("unit", [u.get("id", "") for u in units], errors)
    objective_ids = [
        o.get("id", "") for u in units for o in (u.get("objectives") or [])
    ]
    _require_unique("objective", objective_ids, errors)
    _require_unique("knowledge node", [n.get("id", "") for n in nodes], errors)

    # EDB sequence numbers run across strands within a (stage, track).
    groups: dict[tuple, list[tuple[int, str]]] = {}
    for unit in units:
        sequence = unit.get("sequence")
        if not isinstance(sequence, int) or sequence < 1:
            errors.append(f"{unit.get('id')}: sequence must be a positive integer")
            continue
        group = (unit.get("stage"), unit.get("track", "compulsory"))
        groups.setdefault(group, []).append((sequence, unit.get("id")))
    for group, values in groups.items():
        counts = Counter(seq for seq, _ in values)
        duplicates = sorted(seq for seq, count in counts.items() if count > 1)
        if duplicates:
            errors.append(f"duplicate sequence in {group}: {duplicates}")
        sequences = [seq for seq, _ in values]
        if sequences != sorted(sequences):
            errors.append(
                f"units in {group} are not in ascending EDB sequence order: {sequences}"
            )

    # Rule 6: every unit is validated, one entry in units_checked per unit.
    units_checked: list[dict[str, Any]] = []
    for unit in units:
        checked, unit_errors = _validate_unit(
            unit, stages=stage_by_id, strands=strand_by_id, nodes=node_by_id
        )
        units_checked.append(checked)
        errors.extend(f"{checked['unit_id']}: {message}" for message in unit_errors)

    for node in nodes:
        node_id = node.get("id")
        owner = node.get("ownerUnitId")
        if owner and owner not in unit_by_id:
            errors.append(f"{node_id}: ownerUnitId {owner!r} is not in the payload")
        elif owner and node.get("introducedStage"):
            owner_stage = unit_by_id[owner].get("stage")
            if node.get("introducedStage") != owner_stage:
                errors.append(
                    f"{node_id}: introducedStage {node.get('introducedStage')!r} "
                    f"does not match owner unit stage {owner_stage!r}"
                )
        if not node.get("name_en"):
            errors.append(f"{node_id}: missing name_en")

    for edge in edges:
        if edge.get("type") not in VALID_EDGE_TYPES:
            errors.append(f"unsupported semantic edge type: {edge.get('type')!r}")
        if edge.get("source") not in node_by_id:
            errors.append(f"semantic edge source not found: {edge.get('source')!r}")
        if edge.get("target") not in node_by_id:
            errors.append(f"semantic edge target not found: {edge.get('target')!r}")

    for chapter in chapters:
        for cover in chapter.get("covers", []):
            node_id = cover.get("node_id")
            if node_id not in node_by_id:
                errors.append(f"chapter {chapter.get('id')}: COVERS unknown node {node_id!r}")

    type_counts = {
        "Stage": len(stages),
        "Strand": len(strands),
        "Grade": len(grades),
        "LearningUnit": len(units),
        "LearningObjective": len(objective_ids),
        "KnowledgeNode": len(nodes),
    }
    return {
        "ok": not errors,
        "scope": curriculum.get("scope"),
        "unit_count": len(units),
        "objective_count": len(objective_ids),
        "knowledge_node_count": len(nodes),
        "semantic_edge_count": len(edges),
        "type_counts": type_counts,
        "units_checked": units_checked,
        "errors": errors,
        "warnings": warnings,
    }
