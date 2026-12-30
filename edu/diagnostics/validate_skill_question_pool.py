#!/usr/bin/env python3
"""Structural validation for the supplementary diagnostic question pool.

This validates structure, taxonomy mapping and exact-stem duplication only.
It does not certify pedagogical quality or curriculum alignment.
"""
from __future__ import annotations
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DIAG = ROOT / "edu" / "diagnostics"
POOL = DIAG / "skill-question-pool-draft.json"


def normalize(text: str) -> str:
    return re.sub(r"\s+", " ", str(text).strip().casefold())


def group_for(taxonomy: dict, direction_id: str, label: str):
    direction = taxonomy.get("directions", {}).get(direction_id, {})
    normalized = normalize(label)
    for rule in direction.get("rules", []):
        if any(normalize(part) in normalized for part in rule.get("containsAny", [])):
            return rule.get("groupId")
    return None


def topic_group_for(taxonomy: dict, direction_id: str, label: str):
    direction = taxonomy.get("directions", {}).get(direction_id, {})
    normalized = normalize(label)
    for rule in direction.get("rules", []):
        if any(normalize(part) in normalized for part in rule.get("containsAny", [])):
            return rule.get("groupId")
    return None


def main():
    errors = []
    pool = json.loads(POOL.read_text(encoding="utf-8"))
    skills = json.loads((DIAG / "SKILL_TAXONOMY_DRAFT.json").read_text(encoding="utf-8"))
    topics = json.loads((DIAG / "TOPIC_TAXONOMY_DRAFT.json").read_text(encoding="utf-8"))
    questions = pool.get("questions")
    if pool.get("status") != "teacher_review_draft" or pool.get("reviewStatus") != "teacher_review_draft":
        errors.append("pool must remain teacher_review_draft")
    if not isinstance(questions, list) or not questions:
        errors.append("pool must contain a non-empty questions array")
        questions = []

    active_stems = set()
    active_ids = set()
    for path in DIAG.glob("question-bank-*.json"):
        bank = json.loads(path.read_text(encoding="utf-8"))
        for q in bank.get("questions", []):
            active_stems.add(normalize(q.get("question", "")))
            active_ids.add(q.get("id"))

    seen_ids = set()
    seen_stems = set()
    group_counts = {}
    for index, q in enumerate(questions, 1):
        prefix = f"pool question {index}"
        if not isinstance(q, dict):
            errors.append(f"{prefix}: must be an object")
            continue
        if q.get("status") != "teacher_review_draft":
            errors.append(f"{prefix}: status must be teacher_review_draft")
        for field in ("id", "directionId", "direction", "class", "curriculumId", "topic", "skill", "groupId", "difficulty", "type", "question", "correctText", "explanation"):
            if field not in q or q[field] in (None, ""):
                errors.append(f"{prefix}: missing {field}")
        qid = q.get("id")
        if qid in seen_ids or qid in active_ids:
            errors.append(f"{prefix}: duplicate ID {qid!r}")
        seen_ids.add(qid)
        stem = normalize(q.get("question", ""))
        if stem in seen_stems or stem in active_stems:
            errors.append(f"{prefix}: duplicate question stem")
        seen_stems.add(stem)

        direction_id = q.get("directionId", "")
        mapped_skill = group_for(skills, direction_id, q.get("skill", ""))
        if not mapped_skill:
            errors.append(f"{prefix}: skill is not mapped in SKILL_TAXONOMY_DRAFT.json")
        elif mapped_skill != q.get("groupId"):
            errors.append(f"{prefix}: groupId {q.get('groupId')!r} does not match taxonomy group {mapped_skill!r}")
        mapped_topic = topic_group_for(topics, direction_id, q.get("topic", ""))
        if not mapped_topic:
            errors.append(f"{prefix}: topic is not mapped in TOPIC_TAXONOMY_DRAFT.json")

        if q.get("difficulty") not in {"basic", "medium", "advanced"}:
            errors.append(f"{prefix}: invalid difficulty")
        qtype = q.get("type")
        if qtype in {"choice", "analysis"}:
            options = q.get("options")
            correct_index = q.get("correctIndex")
            if not isinstance(options, list) or len(options) < 2:
                errors.append(f"{prefix}: choice needs at least two options")
            elif not isinstance(correct_index, int) or isinstance(correct_index, bool) or not 0 <= correct_index < len(options):
                errors.append(f"{prefix}: invalid correctIndex")
            elif q.get("correctText") != options[correct_index]:
                errors.append(f"{prefix}: correctText must match options[correctIndex]")
        elif qtype == "short":
            if not isinstance(q.get("acceptedAnswers"), list) or not q["acceptedAnswers"]:
                errors.append(f"{prefix}: short question needs acceptedAnswers")
        else:
            errors.append(f"{prefix}: unsupported type {qtype!r}")
        group_counts[q.get("groupId", "unknown")] = group_counts.get(q.get("groupId", "unknown"), 0) + 1

    expected_groups = {
        "decimal_notation": 2,
        "fraction_equivalence": 2,
        "fluid_pressure_buoyancy": 2,
        "electric_field": 2,
        "gas_laws": 2,
        "relativity": 2,
        "transformers": 2,
        "percent_calculation": 3,
        "phase_transitions": 2,
        "thermal_calculations": 2,
        "optical_phenomena": 2,
        "percent_proportional": 4,
        "equations_inequalities": 2,
        "ohm_law": 2,
        "oscillations_waves": 2,
        "coordinate_interpretation": 3,
        "fraction_operations": 3,
        "sequences": 3,
        "formula_selection": 3,
        "unit_identification": 2,
        "unit_conversion": 3,
        "relationship_analysis": 3,
        "magnetic_effects": 3,
        "electrostatics": 3,
        "astrophysics": 2,
        "interference": 2,
        "thermal_engines": 3,
        "computer_devices": 2,
        "computer_architecture": 2,
        "cryptography": 2,
        "database_relations": 2,
        "file_paths": 2,
        "file_processing": 2,
        "sorting_searching": 2,
        "euclidean_algorithm": 2,
        "ai_literacy": 2,
        "sequence_indexing": 2,
        "function_return": 2,
        "operator_precedence": 2,
        "set_operations": 2,
        "dynamic_programming": 2,
        "recursion": 2,
        "web_development": 2,
        "context_managers": 2,
        "functional_programming": 2,
        "cascade_layers": 2,
        "css_architecture": 2,
        "focus_management": 2,
        "html_metadata": 2,
        "interaction_states": 2,
        "component_system": 2,
        "component_documentation": 2,
        "export_handoff": 2,
        "css_spacing": 2,
        "box_model": 2,
        "resource_paths": 2,
        "css_units": 2,
        "script_loading": 2,
        "object_navigation": 2,
        "frame_structure": 2,
        "shape_tools": 2,
        "text_tool": 2,
        "fill_properties": 2,
        "css_flex_behavior": 2,
        "css_transitions": 2,
        "css_custom_properties": 2,
        "html_dialogs": 2,
        "responsive_grid": 2,
        "alignment": 2,
        "grouping": 2,
        "image_cropping": 2,
        "export_formats": 2,
        "file_organization": 2,
        "motion_preferences": 2,
        "feature_queries": 2,
        "link_security": 2,
        "js_modules": 2,
        "rendering_performance": 2,
        "grid_areas": 2,
        "visual_hierarchy": 2,
        "layout_grid": 2,
        "object_editing": 2,
        "collaboration": 2,
        "frame_constraints": 2,
        "masks_cropping": 2,
        "vector_operations": 2,
        "version_control": 2,
        "file_branching": 2,
        "canvas_organization": 2,
        "variable_types": 2,
        "inspect_properties": 2,
        "design_system_governance": 2,
        "library_release": 2,
    }
    expected_context_counts = {
        ("math", 6, "ru", "coordinate_interpretation"): 1,
        ("math", 6, "ru", "fraction_operations"): 1,
        ("math", 6, "ru", "percent_calculation"): 1,
        ("math", 9, "ru", "sequences"): 1,
        ("physics", 7, "ru", "formula_selection"): 1,
        ("physics", 7, "ru", "unit_conversion"): 1,
        ("physics", 7, "ru", "relationship_analysis"): 1,
        ("physics", 8, "ru", "magnetic_effects"): 1,
        ("physics", 8, "ru", "phase_transitions"): 2,
        ("physics", 8, "ru", "thermal_calculations"): 2,
        ("physics", 10, "ru-2026-2027-basic", "electrostatics"): 2,
        ("physics", 10, "ru-2026-2027-basic", "thermal_engines"): 2,
    }
    context_counts = {}
    for q in questions:
        key = (q.get("directionId"), q.get("class"), q.get("curriculumId"), q.get("groupId"))
        context_counts[key] = context_counts.get(key, 0) + 1
    for key, expected in expected_context_counts.items():
        if context_counts.get(key, 0) != expected:
            errors.append(f"expected {expected} draft questions for context {key}, got {context_counts.get(key, 0)}")

    if len(questions) != sum(expected_groups.values()):
        errors.append(f"expected {sum(expected_groups.values())} draft questions, got {len(questions)}")
    if group_counts != expected_groups:
        errors.append(f"expected group counts {expected_groups}, got {group_counts}")

    if errors:
        print(f"FAILED ({len(errors)} errors):")
        for error in errors:
            print(" - " + error)
        raise SystemExit(1)
    print(f"Supplementary pool structure passed: {len(questions)} questions across {len(group_counts)} groups.")
    print("No exact question-stem duplicates found against active banks.")
    print("Pedagogical review and curriculum alignment are still required.")


if __name__ == "__main__":
    main()
