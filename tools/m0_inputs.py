#!/usr/bin/env python3
"""M0 stakeholder decisions, evidence and SRR gate evaluation.

Bundled current records contain no customer answers. Synthetic complete records are
used only in memory for mutation tests and never authorize M0, M1 or laser emission.
"""
from __future__ import annotations

import copy
import re
from pathlib import Path

from m1_evidence import load_csv, load_json, validate_schema

ROOT = Path(__file__).resolve().parents[1]
QUESTION_IDS = {f"Q-{index:03d}" for index in range(1, 19)}
G0_IDS = {f"G0-{index:02d}" for index in range(1, 11)}
APPROVAL_ROLES = {"Customer", "Systems", "Requirements", "Metrology", "V&V", "Safety"}
GATE_REQUIRED_EVIDENCE = {
    "G0-01": {"SRR-SEMANTIC-COVERAGE-REVIEW"},
    "G0-02": {"M0-BUILDING-ACCEPTANCE-REVIEW"},
    "G0-03": {"SRR-SEMANTIC-COVERAGE-REVIEW"},
    "G0-04": {"M0-PHASE-M1-INPUT-REVIEW"},
    "G0-05": {"M0-HAZARD-COVERAGE-REVIEW"},
    "G0-06": {"M0-METROLOGY-REVIEW"},
    "G0-07": {"M0-DOORS-IMPORT-REVIEW"},
    "G0-08": {"M0-REFERENCE-STRATEGY-REVIEW"},
    "G0-09": {"M0-QA-REVIEW"},
    "G0-10": {"M0-ROLE-ASSIGNMENT-REVIEW"},
}
GATE_REQUIRED_ASPECTS = {
    "G0-02": {"Q-003-RANGE", "Q-003-POINT", "Q-003-BUILDING"},
    "G0-04": {"Q-001-JURISDICTION", "Q-002-INDOOR", "Q-004-M1-SURFACES", "Q-012-M1-REFERENCE", "Q-017-M1-REFERENCE"},
    "G0-07": {"Q-014-DOORS-PRODUCT"},
    "G0-08": {"Q-012-M1-REFERENCE", "Q-017-M1-REFERENCE"},
    "G0-10": {"Q-013-TEAM"},
}


def aspect(aspect_id, title, gate, requirements=(), cases=()):
    return {
        "aspect_id": aspect_id,
        "title": title,
        "closure_gate": gate,
        "linked_requirement_ids": list(requirements),
        "linked_case_ids": list(cases),
    }


QUESTION_SPECS = [
    ("Q-001", "TBD-139", "Какая страна применения и юрисдикция испытаний?", "Заказчик", "M0-SRR", [
        aspect("Q-001-JURISDICTION", "Страна применения и юрисдикция", "M0-SRR", ["SYS-025", "SYS-044"], ["VC-SAF-001"]),
    ]),
    ("Q-002", "TBD-140", "Какая максимальная дальность внутреннего и наружного вариантов?", "Заказчик", "M0-SRR", [
        aspect("Q-002-INDOOR", "Максимальная внутренняя дальность", "M0-SRR", ["SYS-001"], ["EXP-M1-002"]),
        aspect("Q-002-OUTDOOR", "Максимальная наружная дальность", "M6-OUTDOOR-TRR", ["SYS-001"]),
    ]),
    ("Q-003", "TBD-141", "Какая допустимая ошибка дальности, координаты точки и всего здания?", "Заказчик и метролог", "M0-SRR", [
        aspect("Q-003-RANGE", "Допустимая ошибка дальности", "M0-SRR", ["SYS-002"], ["EXP-M2-001"]),
        aspect("Q-003-POINT", "Допустимая ошибка координаты точки", "M0-SRR", ["SYS-004"], ["VC-SCAN-003"]),
        aspect("Q-003-BUILDING", "Допустимая ошибка всего здания и регистрации", "M0-SRR", ["SYS-026", "SYS-027", "SYS-028"], ["VC-REG-001"]),
    ]),
    ("Q-004", "TBD-142", "Какие поверхности, коэффициенты отражения, цвет, глянец, стекло и влажность?", "Заказчик и метролог", "M1-TRR", [
        aspect("Q-004-M1-SURFACES", "M1-матрица поверхностей и предельных условий", "M0-SRR", ["SYS-019", "SYS-024"], ["EXP-M1-004", "EXP-M2-002"]),
        aspect("Q-004-FULL-ENVELOPE", "Полный эксплуатационный конверт поверхностей", "M1-TRR", ["SYS-019", "SYS-024"], ["EXP-M2-002", "VC-ENV-001"]),
    ]),
    ("Q-005", "TBD-143", "Какой диапазон углов падения луча допустим?", "Системный архитектор", "M2-PDR", [
        aspect("Q-005-INCIDENCE", "Диапазон углов падения", "M2-PDR", ["SYS-019", "SYS-024"], ["EXP-M1-004", "EXP-M2-002"]),
    ]),
    ("Q-006", "TBD-144", "Какие освещённость и спектр солнечной засветки?", "Оптика и метролог", "M2-PDR", [
        aspect("Q-006-ILLUMINATION", "Внутренняя освещённость и спектр", "M2-PDR", ["SYS-019", "SYS-024"], ["EXP-M1-004", "EXP-M2-002"]),
        aspect("Q-006-OUTDOOR", "Наружная засветка и спектр", "M6-OUTDOOR-TRR", ["SYS-019", "SYS-024"]),
    ]),
    ("Q-007", "TBD-145", "Какие температура, влажность, пыль, ветер, вибрация и транспортировка?", "Системный архитектор", "M3-CDR", [
        aspect("Q-007-ENVIRONMENT", "Среда, вибрация и транспортировка", "M3-CDR", ["SYS-019", "SYS-034"], ["EXP-M1-006", "VC-ENV-001", "VC-OPS-001"]),
    ]),
    ("Q-008", "TBD-146", "Какие поле сканирования, плотность точек и допустимое время полного скана?", "Заказчик и Systems", "M2-PDR", [
        aspect("Q-008-SCAN-PRODUCTIVITY", "Поле, шаг, полнота и время скана", "M2-PDR", ["SYS-029", "SYS-030", "SYS-032", "SYS-033"], ["VC-SCAN-002", "VC-COVERAGE-001"]),
    ]),
    ("Q-009", "TBD-147", "Какое допустимое время измерения одной точки?", "Заказчик и FPGA", "M2-PDR", [
        aspect("Q-009-POINT-TIME", "Время одной точки при заданном качестве", "M2-PDR", ["SYS-031"], ["VC-PERF-001"]),
    ]),
    ("Q-010", "TBD-148", "Какие масса, габариты, питание и автономность?", "Заказчик и Systems", "M3-CDR", [
        aspect("Q-010-PHYSICAL-INTEGRATION", "Масса, габариты, питание и автономность", "M3-CDR", ["SYS-034", "SYS-039", "SYS-041"], ["VC-OPS-001", "VC-SAF-002"]),
    ]),
    ("Q-011", "TBD-149", "Какой бюджет прототипа и целевой стоимости серийного варианта?", "Заказчик", "M1-TRR", [
        aspect("Q-011-BUDGET", "Бюджет прототипа и серийной стоимости", "M1-TRR"),
    ]),
    ("Q-012", "TBD-150", "Какие приборы, калиброванная база, тахеометр и климатическая камера доступны?", "Метролог и V&V", "M0-SRR", [
        aspect("Q-012-M1-REFERENCE", "Доступная M1 независимая дальномерная база", "M0-SRR", ["SYS-012"], ["EXP-M1-001"]),
        aspect("Q-012-FACILITIES", "Тахеометр, климатическая и вибрационная база", "M3-CDR", ["SYS-012", "SYS-019"], ["EXP-M1-006", "VC-ENV-001"]),
    ]),
    ("Q-013", "TBD-151", "Какие компетенции и трудозатраты команды доступны?", "Заказчик и Systems", "M0-SRR", [
        aspect("Q-013-TEAM", "Компетенции, лица и трудозатраты", "M0-SRR"),
    ]),
    ("Q-014", "TBD-152", "IBM DOORS Classic или DOORS Next?", "Requirements и Configuration Manager", "M0-SRR", [
        aspect("Q-014-DOORS-PRODUCT", "Целевой продукт DOORS и версия импорта", "M0-SRR"),
    ]),
    ("Q-015", "TBD-153", "Есть ли существующие FPGA, отладочные платы, ADC/TDC и лицензии САПР?", "FPGA и Systems", "M2-PDR", [
        aspect("Q-015-FPGA-RESOURCES", "Доступные FPGA/ADC/TDC и лицензии", "M2-PDR", ["SYS-017"], ["VC-IF-001"]),
    ]),
    ("Q-016", "TBD-154", "Требуется ли выгрузка в E57/LAS/PLY или внутренний формат BIM/CAD?", "Прикладное ПО и заказчик", "M2-PDR", [
        aspect("Q-016-EXPORT-FORMATS", "Форматы обмена и BIM/CAD", "M2-PDR", ["SYS-009", "SYS-010"], ["VC-DATA-001"]),
    ]),
    ("Q-017", "TBD-155", "Какая независимая геодезическая основа и точность контрольных точек доступны?", "Геодезист и метролог", "M1-TRR", [
        aspect("Q-017-M1-REFERENCE", "M1 стратегия независимой геометрической основы", "M0-SRR", ["SYS-012"], ["EXP-M1-001"]),
        aspect("Q-017-M5-NETWORK", "M5 геодезическая сеть и check points", "M5-VALIDATION", ["SYS-008", "SYS-028"], ["VC-REG-001"]),
    ]),
    ("Q-018", "TBD-156", "Допустимы ли наружные испытания, ограждение зоны и наблюдатели?", "Safety Lead", "M6-OUTDOOR-TRR", [
        aspect("Q-018-OUTDOOR-TRIALS", "Наружные испытания, зона и наблюдатели", "M6-OUTDOOR-TRR", ["SYS-025", "SYS-044"], ["VC-SAF-001"]),
    ]),
]


def unanswered_decision() -> dict:
    return {
        "status": "UNANSWERED",
        "value": None,
        "units": None,
        "applicability": None,
        "evidence_ids": [],
        "decided_by": None,
        "decided_at": None,
        "independent_review": {
            "decision": "PENDING",
            "reviewer_id": None,
            "reviewed_at": None,
            "review_reference": None,
        },
    }


def make_current_question_register() -> dict:
    questions = []
    for question_id, tbd_id, text, owner, parent_gate, aspects in QUESTION_SPECS:
        question_aspects = copy.deepcopy(aspects)
        for item in question_aspects:
            item["decision"] = unanswered_decision()
        questions.append({
            "question_id": question_id,
            "tbd_id": tbd_id,
            "question": text,
            "owner": owner,
            "parent_closure_gate": parent_gate,
            "aspects": question_aspects,
        })
    return {"schema_version": "0.1.0", "questions": questions}


def make_current_gate_record() -> dict:
    statuses = {
        "G0-01": "PLANNED",
        "G0-02": "BLOCKED",
        "G0-03": "PLANNED",
        "G0-04": "BLOCKED",
        "G0-05": "PLANNED",
        "G0-06": "PLANNED",
        "G0-07": "BLOCKED",
        "G0-08": "BLOCKED",
        "G0-09": "PLANNED",
        "G0-10": "BLOCKED",
    }
    return {
        "schema_version": "0.1.0",
        "gate_id": "M0-SRR",
        "baseline_commit": None,
        "gates": [
            {
                "gate_id": gate_id,
                "status": statuses[gate_id],
                "preparation_refs": ["docs/00-governance/control-gates.md", "docs/00-governance/m0-input-decisions-and-srr.md"],
                "evidence_ids": [],
            }
            for gate_id in sorted(G0_IDS)
        ],
        "overall_decision": "M0_NOT_READY",
        "m1_entry_authorized": False,
        "approvals": [],
        "blocking_issue_ids": ["ISSUE-2", "ISSUE-3"],
    }


def aspect_map(register: dict) -> dict:
    result = {}
    for question in register["questions"]:
        for item in question["aspects"]:
            result[item["aspect_id"]] = item
    return result


def evidence_map(register: dict) -> dict:
    return {item["evidence_id"]: item for item in register["evidence"]}


def synthetic_markers(item: dict) -> bool:
    review = item["independent_review"]
    return (
        item["evidence_id"].startswith("EVD-SIM")
        or item["uri"].startswith("test://")
        or item["sha256"] == "00" * 32
        or (review["reviewer_id"] or "").startswith("SIM-")
        or (review["review_reference"] or "").startswith("test://")
    )


def validate_question_model(
    register: dict,
    evidence_register: dict,
    tbd_rows: list[dict[str, str]],
    requirement_ids: set[str],
    case_ids: set[str],
    allow_synthetic: bool = False,
) -> list[str]:
    errors: list[str] = []
    questions = register["questions"]
    question_ids = {question["question_id"] for question in questions}
    if len(question_ids) != len(questions) or question_ids != QUESTION_IDS:
        errors.append("question set must contain unique Q-001…Q-018")
    aspects = aspect_map(register)
    aspect_count = sum(len(question["aspects"]) for question in questions)
    if len(aspects) != aspect_count:
        errors.append("duplicate aspect_id")
    expected_aspects = {
        item["aspect_id"] for _, _, _, _, _, question_aspects in QUESTION_SPECS for item in question_aspects
    }
    if set(aspects) != expected_aspects:
        errors.append(f"aspect set mismatch: {sorted(set(aspects) ^ expected_aspects)}")
    evidence = evidence_map(evidence_register)
    if len(evidence) != len(evidence_register["evidence"]):
        errors.append("duplicate evidence_id")
    tbd_by_id = {row["tbd_id"]: row for row in tbd_rows}

    for question in questions:
        question_id = question["question_id"]
        tbd = tbd_by_id.get(question["tbd_id"])
        if tbd is None:
            errors.append(f"{question_id}: missing parent {question['tbd_id']}")
        else:
            if tbd["parent_id"] != question_id or tbd["field"] != "answer":
                errors.append(f"{question_id}: invalid TBD parent mapping")
            if tbd["owner"] != question["owner"] or tbd["closure_gate"] != question["parent_closure_gate"]:
                errors.append(f"{question_id}: owner/closure gate differs from TBD register")
        accepted_count = 0
        for item in question["aspects"]:
            aspect_id = item["aspect_id"]
            for req_id in item["linked_requirement_ids"]:
                if req_id not in requirement_ids:
                    errors.append(f"{aspect_id}: unknown requirement {req_id}")
            for case_id in item["linked_case_ids"]:
                if case_id not in case_ids:
                    errors.append(f"{aspect_id}: unknown verification case {case_id}")
            decision = item["decision"]
            status = decision["status"]
            if status == "ACCEPTED":
                accepted_count += 1
                value = decision["value"] or ""
                if re.search(r"\b(TBD|TBC|ASSUME)\b", value, flags=re.IGNORECASE):
                    errors.append(f"{aspect_id}: placeholder token in accepted value")
                if not decision["applicability"]:
                    errors.append(f"{aspect_id}: accepted decision lacks applicability")
                if not decision["decided_by"] or not decision["decided_at"]:
                    errors.append(f"{aspect_id}: accepted decision lacks owner/date")
                review = decision["independent_review"]
                if review["decision"] != "APPROVED" or not review["reviewer_id"] or not review["reviewed_at"] or not review["review_reference"]:
                    errors.append(f"{aspect_id}: accepted decision lacks independent approval")
                if not decision["evidence_ids"]:
                    errors.append(f"{aspect_id}: accepted decision lacks evidence")
                for evidence_id in decision["evidence_ids"]:
                    item_evidence = evidence.get(evidence_id)
                    if item_evidence is None:
                        errors.append(f"{aspect_id}: unknown evidence {evidence_id}")
                        continue
                    if item_evidence["subject_id"] != aspect_id:
                        errors.append(f"{aspect_id}: evidence {evidence_id} has wrong subject")
                    if item_evidence["source_type"] == "SIM":
                        errors.append(f"{aspect_id}: SIM evidence cannot close an input decision")
                    if item_evidence["source_type"] not in allowed_source_types(aspect_id):
                        errors.append(f"{aspect_id}: source type {item_evidence['source_type']} is not applicable")
                    evidence_review = item_evidence["independent_review"]
                    if (
                        evidence_review["decision"] != "APPROVED"
                        or not evidence_review["reviewer_id"]
                        or not evidence_review["reviewed_at"]
                        or not evidence_review["review_reference"]
                    ):
                        errors.append(f"{aspect_id}: evidence {evidence_id} lacks independent approval")
                    if not allow_synthetic and synthetic_markers(item_evidence):
                        errors.append(f"{aspect_id}: synthetic evidence markers are not operational proof")
                if not allow_synthetic and (
                    (decision["decided_by"] or "").startswith("SIM-")
                    or (review["reviewer_id"] or "").startswith("SIM-")
                    or (review["review_reference"] or "").startswith("test://")
                ):
                    errors.append(f"{aspect_id}: synthetic decision/review identity")
        if tbd is not None:
            all_accepted = accepted_count == len(question["aspects"])
            if all_accepted and tbd["status"] != "CLOSED":
                errors.append(f"{question_id}: all aspects accepted but parent TBD is not CLOSED")
            if all_accepted and not tbd["closed_at"]:
                errors.append(f"{question_id}: CLOSED parent lacks closed_at")
            if not all_accepted and tbd["status"] == "CLOSED":
                errors.append(f"{question_id}: parent TBD closed with open aspects")
    return errors


def validate_gate_evidence(
    gate_record: dict,
    evidence_register: dict,
    allow_synthetic: bool = False,
) -> tuple[list[str], list[str]]:
    errors: list[str] = []
    blockers: list[str] = []
    gates = {gate["gate_id"]: gate for gate in gate_record["gates"]}
    if len(gates) != len(gate_record["gates"]) or set(gates) != G0_IDS:
        errors.append("G0 gate set mismatch")
    evidence = evidence_map(evidence_register)
    for gate_id in sorted(G0_IDS & set(gates)):
        gate = gates[gate_id]
        evidence_ids = gate["evidence_ids"]
        if gate["status"] == "PASS":
            if not evidence_ids:
                errors.append(f"{gate_id}: PASS without evidence")
            covered: set[str] = set()
            for evidence_id in evidence_ids:
                item = evidence.get(evidence_id)
                if item is None:
                    errors.append(f"{gate_id}: unknown evidence {evidence_id}")
                    continue
                subject = item["subject_id"]
                if subject not in GATE_REQUIRED_EVIDENCE[gate_id]:
                    errors.append(f"{gate_id}: unrelated gate evidence {subject}")
                else:
                    covered.add(subject)
                if item["source_type"] != "GATE_REVIEW":
                    errors.append(f"{gate_id}: {evidence_id} is not GATE_REVIEW")
                review = item["independent_review"]
                if review["decision"] != "APPROVED" or not review["reviewer_id"] or not review["reviewed_at"] or not review["review_reference"]:
                    errors.append(f"{gate_id}: gate evidence lacks independent approval")
                if not allow_synthetic and synthetic_markers(item):
                    errors.append(f"{gate_id}: synthetic gate evidence is not operational proof")
            missing = GATE_REQUIRED_EVIDENCE[gate_id] - covered
            if missing:
                errors.append(f"{gate_id}: missing gate evidence {sorted(missing)}")
        elif gate["status"] == "PLANNED" and evidence_ids:
            errors.append(f"{gate_id}: PLANNED gate has evidence_ids")
        if gate["status"] != "PASS":
            blockers.append(f"{gate_id}={gate['status']}")
    return errors, blockers


def evaluate_m0(
    gate_record: dict,
    question_register: dict,
    evidence_register: dict,
    tbd_rows: list[dict[str, str]],
    requirement_ids: set[str],
    case_ids: set[str],
    allow_synthetic: bool = False,
) -> dict:
    errors = validate_question_model(
        question_register, evidence_register, tbd_rows, requirement_ids, case_ids, allow_synthetic
    )
    gate_errors, blockers = validate_gate_evidence(gate_record, evidence_register, allow_synthetic)
    errors.extend(gate_errors)
    aspects = aspect_map(question_register)
    for gate_id, required_aspects in GATE_REQUIRED_ASPECTS.items():
        gate = next((item for item in gate_record["gates"] if item["gate_id"] == gate_id), None)
        if gate is not None and gate["status"] == "PASS":
            for aspect_id in sorted(required_aspects):
                item = aspects.get(aspect_id)
                if item is None or item["decision"]["status"] != "ACCEPTED":
                    blockers.append(f"{gate_id}: unaccepted {aspect_id}")
    if not gate_record["baseline_commit"]:
        blockers.append("M0 baseline commit is absent")
    elif not allow_synthetic and gate_record["baseline_commit"] in {"aa" * 20, "00" * 20}:
        errors.append("synthetic M0 baseline commit")
    for issue_id in gate_record["blocking_issue_ids"]:
        blockers.append(f"blocking issue {issue_id}")

    approvals = gate_record["approvals"]
    approval_roles = set()
    people = set()
    for approval in approvals:
        role = approval["role"]
        person = approval["person_id"]
        if role in approval_roles:
            errors.append(f"duplicate M0 approval role {role}")
        if person in people:
            errors.append(f"person {person} occupies multiple M0 approval roles")
        approval_roles.add(role)
        people.add(person)
        if approval["decision"] != "APPROVE":
            blockers.append(f"{role} approval={approval['decision']}")
        if not allow_synthetic and (person.startswith("SIM-") or approval["signature_reference"].startswith("test://")):
            errors.append(f"synthetic M0 approval identity: {role}")
    for role in sorted(APPROVAL_ROLES - approval_roles):
        blockers.append(f"missing M0 approval: {role}")

    computed = "M0_NOT_READY" if errors or blockers else "M0_PASS"
    if gate_record["overall_decision"] != computed:
        errors.append(f"overall_decision={gate_record['overall_decision']} but computed={computed}")
    expected_entry = computed == "M0_PASS"
    if gate_record["m1_entry_authorized"] is not expected_entry:
        errors.append("m1_entry_authorized does not follow computed M0 decision")
    return {
        "errors": errors,
        "blockers": sorted(set(blockers)),
        "computed_decision": computed,
        "m1_entry_computed": expected_entry,
    }


DEFAULT_SOURCE_TYPES = {"CUSTOMER_DECISION", "MANUFACTURER", "CALC", "EXP", "CONF"}
SOURCE_TYPES_BY_ASPECT = {
    "Q-001-JURISDICTION": {"CUSTOMER_DECISION"},
    "Q-002-INDOOR": {"CUSTOMER_DECISION"},
    "Q-002-OUTDOOR": {"CUSTOMER_DECISION"},
    "Q-003-RANGE": {"CUSTOMER_DECISION"},
    "Q-003-POINT": {"CUSTOMER_DECISION"},
    "Q-003-BUILDING": {"CUSTOMER_DECISION"},
    "Q-011-BUDGET": {"CUSTOMER_DECISION"},
    "Q-012-M1-REFERENCE": {"MANUFACTURER", "EXP", "CONF"},
    "Q-012-FACILITIES": {"CUSTOMER_DECISION", "MANUFACTURER", "EXP", "CONF"},
    "Q-013-TEAM": {"CUSTOMER_DECISION", "GATE_REVIEW"},
    "Q-014-DOORS-PRODUCT": {"CUSTOMER_DECISION", "MANUFACTURER"},
    "Q-015-FPGA-RESOURCES": {"CUSTOMER_DECISION", "MANUFACTURER"},
    "Q-017-M1-REFERENCE": {"MANUFACTURER", "EXP", "CONF"},
    "Q-017-M5-NETWORK": {"EXP", "CONF"},
    "Q-018-OUTDOOR-TRIALS": {"CUSTOMER_DECISION", "GATE_REVIEW"},
}


def allowed_source_types(aspect_id: str) -> set[str]:
    return SOURCE_TYPES_BY_ASPECT.get(aspect_id, DEFAULT_SOURCE_TYPES)


def make_synthetic_complete_m0(root: Path = ROOT) -> tuple[dict, dict, dict, list[dict[str, str]]]:
    questions = make_current_question_register()
    evidence_items = []
    evidence_index = 0
    for question in questions["questions"]:
        for item in question["aspects"]:
            evidence_index += 1
            evidence_id = f"EVD-SIM-{evidence_index:03d}"
            aspect_id = item["aspect_id"]
            review = {
                "decision": "APPROVED",
                "reviewer_id": "SIM-INDEPENDENT-REVIEWER",
                "reviewed_at": "2026-12-17T00:00:00Z",
                "review_reference": "test://m0/review/decision",
            }
            evidence_items.append({
                "evidence_id": evidence_id,
                "subject_id": aspect_id,
                "source_type": sorted(allowed_source_types(aspect_id))[0],
                "uri": f"test://m0/evidence/{evidence_index:03d}",
                "sha256": "55" * 32,
                "applicability": "SIM applicability; not a real decision",
                "owner": "SIM-OWNER",
                "independent_review": copy.deepcopy(review),
            })
            item["decision"] = {
                "status": "ACCEPTED",
                "value": "SIM value; not a customer answer",
                "units": "SIM",
                "applicability": "SIM scope only",
                "evidence_ids": [evidence_id],
                "decided_by": "SIM-CUSTOMER",
                "decided_at": "2026-12-17T00:00:00Z",
                "independent_review": review,
            }
    gate_record = make_current_gate_record()
    for gate in gate_record["gates"]:
        gate_id = gate["gate_id"]
        gate["status"] = "PASS"
        evidence_ids = []
        for subject in sorted(GATE_REQUIRED_EVIDENCE[gate_id]):
            evidence_index += 1
            evidence_id = f"EVD-SIM-{evidence_index:03d}"
            evidence_ids.append(evidence_id)
            evidence_items.append({
                "evidence_id": evidence_id,
                "subject_id": subject,
                "source_type": "GATE_REVIEW",
                "uri": f"test://m0/gate/{evidence_index:03d}",
                "sha256": "55" * 32,
                "applicability": "SIM gate review only",
                "owner": "SIM-GATE-OWNER",
                "independent_review": {
                    "decision": "APPROVED",
                    "reviewer_id": "SIM-GATE-REVIEWER",
                    "reviewed_at": "2026-12-17T00:00:00Z",
                    "review_reference": "test://m0/gate/review",
                },
            })
        gate["evidence_ids"] = evidence_ids
    gate_record["baseline_commit"] = "aa" * 20
    gate_record["overall_decision"] = "M0_PASS"
    gate_record["m1_entry_authorized"] = True
    gate_record["blocking_issue_ids"] = []
    gate_record["approvals"] = [
        {
            "role": role,
            "person_id": f"SIM-{role.upper().replace(' ', '-')}",
            "decision": "APPROVE",
            "signed_at": "2026-12-17T00:00:00Z",
            "signature_reference": f"test://m0/signature/{index}",
        }
        for index, role in enumerate(sorted(APPROVAL_ROLES))
    ]
    tbd_rows = load_csv(root / "doors/csv/tbd_register.csv")
    for row in tbd_rows:
        if row["parent_type"] == "open-questions.md":
            row["status"] = "CLOSED"
            row["closed_at"] = "2026-12-17"
    return gate_record, questions, {"schema_version": "0.1.0", "evidence": evidence_items}, tbd_rows


def current_m0_paths(root: Path = ROOT) -> tuple[Path, Path, Path]:
    return (
        root / "data/examples/m0-gate-record-example.json",
        root / "data/m0/question-decisions.json",
        root / "data/m0/evidence-register.json",
    )


def evaluate_current_m0(root: Path = ROOT) -> dict:
    gate_path, questions_path, evidence_path = current_m0_paths(root)
    requirement_ids = {row["id"] for row in load_csv(root / "doors/csv/system_requirements.csv")}
    case_ids = {row["id"] for row in load_csv(root / "doors/csv/verification_cases.csv")}
    return evaluate_m0(
        load_json(gate_path),
        load_json(questions_path),
        load_json(evidence_path),
        load_csv(root / "doors/csv/tbd_register.csv"),
        requirement_ids,
        case_ids,
    )
