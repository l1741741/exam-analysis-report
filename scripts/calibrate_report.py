#!/usr/bin/env python3
"""Audit a finished exam-analysis draft against its verified score model."""

from __future__ import annotations

import argparse
import json
import re
import sys
from collections import Counter
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from pathlib import Path
from typing import Any

from check_scores import audit_score_model


RATE_QUANTUM = Decimal("0.1")
SCORE_NUMBER_PATTERN = re.compile(r"(?<![\d.])(\d+(?:\.\d+)?)\s*分(?!钟|次|题|米|秒)")
FULL_SCORE_GAIN_PATTERN = re.compile(r"多拿|增加|提高|提升|再得|再拿|补回")


def _result() -> dict[str, Any]:
    return {"valid": False, "errors": [], "warnings": []}


def _as_decimal(value: Any, field: str, errors: list[str]) -> Decimal | None:
    if isinstance(value, bool):
        errors.append(f"{field} must be a number, not a boolean")
        return None
    try:
        number = Decimal(str(value))
    except (InvalidOperation, TypeError, ValueError):
        errors.append(f"{field} must be a valid number")
        return None
    if not number.is_finite():
        errors.append(f"{field} must be finite")
        return None
    return number


def _normalise(text: str) -> str:
    return re.sub(r"\s+", "", text)


def _nonempty_text(value: Any, field: str, errors: list[str]) -> str | None:
    if not isinstance(value, str) or not value.strip():
        errors.append(f"{field} must be a non-empty string")
        return None
    return value.strip()


def _rate(earned_mark: Decimal, full_mark: Decimal) -> Decimal:
    return (earned_mark / full_mark * Decimal("100")).quantize(RATE_QUANTUM, rounding=ROUND_HALF_UP)


def _extract_stage_goals(report_text: str) -> str | None:
    heading = re.search(r"(?m)^\s{0,3}#{0,6}\s*五、阶段目标\s*$", report_text)
    if heading is None:
        return None
    following = report_text[heading.end() :]
    next_heading = re.search(r"(?m)^\s{0,3}#{1,6}\s*[一二三四五六七八九十]+、", following)
    return following[: next_heading.start()] if next_heading else following


def _report_contains(report_text: str, excerpt: str) -> bool:
    return _normalise(excerpt) in _normalise(report_text)


def _audit_score_table(
    claims: dict[str, Any],
    sections: dict[str, tuple[Decimal, Decimal]],
    total_full_mark: Decimal,
    total_earned_mark: Decimal,
    report_text: str,
    errors: list[str],
) -> None:
    rows = claims.get("score_table")
    if not isinstance(rows, list):
        errors.append("score_table must be a list")
        return

    seen_names: set[str] = set()
    for index, row in enumerate(rows):
        label = f"score_table[{index}]"
        if not isinstance(row, dict):
            errors.append(f"{label} must be an object")
            continue
        name = _nonempty_text(row.get("name"), f"{label}.name", errors)
        if name is None:
            continue
        if name in seen_names:
            errors.append(f"score_table has duplicate section: {name}")
            continue
        seen_names.add(name)
        if name not in sections:
            errors.append(f"score_table section is not in score model: {name}")
            continue

        full_mark = _as_decimal(row.get("full_mark"), f"{label}.full_mark", errors)
        earned_mark = _as_decimal(row.get("earned_mark"), f"{label}.earned_mark", errors)
        lost_mark = _as_decimal(row.get("lost_mark"), f"{label}.lost_mark", errors)
        score_rate = _as_decimal(row.get("score_rate"), f"{label}.score_rate", errors)
        excerpt = _nonempty_text(row.get("report_text"), f"{label}.report_text", errors)
        if None in (full_mark, earned_mark, lost_mark, score_rate):
            continue

        expected_full, expected_earned = sections[name]
        expected_lost = expected_full - expected_earned
        expected_rate = _rate(expected_earned, expected_full)
        if (full_mark, earned_mark, lost_mark, score_rate) != (
            expected_full,
            expected_earned,
            expected_lost,
            expected_rate,
        ):
            errors.append(f"score_table values for {name} do not match the score model")
        if excerpt is not None and not _report_contains(report_text, excerpt):
            errors.append(f"score_table report_text for {name} is not present in the final report")

    if seen_names != set(sections):
        missing = sorted(set(sections) - seen_names)
        extra = sorted(seen_names - set(sections))
        if missing:
            errors.append(f"score_table is missing sections: {', '.join(missing)}")
        if extra:
            errors.append(f"score_table includes unverified sections: {', '.join(extra)}")

    total_row = claims.get("total_row")
    if not isinstance(total_row, dict):
        errors.append("total_row must be an object")
        return
    full_mark = _as_decimal(total_row.get("full_mark"), "total_row.full_mark", errors)
    earned_mark = _as_decimal(total_row.get("earned_mark"), "total_row.earned_mark", errors)
    lost_mark = _as_decimal(total_row.get("lost_mark"), "total_row.lost_mark", errors)
    score_rate = _as_decimal(total_row.get("score_rate"), "total_row.score_rate", errors)
    excerpt = _nonempty_text(total_row.get("report_text"), "total_row.report_text", errors)
    if None not in (full_mark, earned_mark, lost_mark, score_rate):
        expected = (
            total_full_mark,
            total_earned_mark,
            total_full_mark - total_earned_mark,
            _rate(total_earned_mark, total_full_mark),
        )
        if (full_mark, earned_mark, lost_mark, score_rate) != expected:
            errors.append("total_row values do not match the score model")
    if excerpt is not None and not _report_contains(report_text, excerpt):
        errors.append("total_row.report_text is not present in the final report")


def _audit_targets(
    claims: dict[str, Any],
    score_model: dict[str, Any],
    sections: dict[str, tuple[Decimal, Decimal]],
    stage_goals: str,
    errors: list[str],
) -> None:
    model_targets = {item["name"].strip(): item for item in score_model.get("targets", [])}
    target_claims = claims.get("target_claims")
    if not isinstance(target_claims, list):
        errors.append("target_claims must be a list")
        return

    seen_names: set[str] = set()
    allowed_score_numbers: Counter[Decimal] = Counter()
    target_excerpts: list[str] = []
    full_score_names = {name for name, (full, earned) in sections.items() if full == earned}

    for index, claim in enumerate(target_claims):
        label = f"target_claims[{index}]"
        if not isinstance(claim, dict):
            errors.append(f"{label} must be an object")
            continue
        name = _nonempty_text(claim.get("name"), f"{label}.name", errors)
        kind = _nonempty_text(claim.get("kind"), f"{label}.kind", errors)
        excerpt = _nonempty_text(claim.get("report_text"), f"{label}.report_text", errors)
        if name is None or kind is None:
            continue
        if name in seen_names:
            errors.append(f"target_claims has duplicate section: {name}")
            continue
        seen_names.add(name)
        if name not in model_targets or name not in sections:
            errors.append(f"target_claims section is not in score model targets: {name}")
            continue

        current_mark = _as_decimal(claim.get("current_mark"), f"{label}.current_mark", errors)
        target_mark = _as_decimal(claim.get("target_mark"), f"{label}.target_mark", errors)
        gain_mark = _as_decimal(claim.get("gain_mark"), f"{label}.gain_mark", errors)
        if None in (current_mark, target_mark, gain_mark):
            continue
        expected = model_targets[name]
        expected_current = sections[name][1]
        expected_target = Decimal(str(expected["target_mark"]))
        expected_gain = Decimal(str(expected["gain_mark"]))
        if (current_mark, target_mark, gain_mark) != (expected_current, expected_target, expected_gain):
            errors.append(f"target_claims values for {name} do not match the score model")
        if kind not in {"gain", "maintenance"}:
            errors.append(f"{label}.kind must be gain or maintenance")
        elif gain_mark > 0 and kind != "gain":
            errors.append(f"target_claims kind for {name} must be gain when gain_mark is positive")
        elif gain_mark == 0 and kind != "maintenance":
            errors.append(f"target_claims kind for {name} must be maintenance when gain_mark is zero")
        if name in full_score_names and (kind != "maintenance" or gain_mark != 0):
            errors.append(f"full-score section {name} can only have a maintenance target")
        if excerpt is not None and not _report_contains(stage_goals, excerpt):
            errors.append(f"target_claims report_text for {name} is not present in stage goals")
        elif excerpt is not None:
            target_excerpts.append(_normalise(excerpt))
        allowed_score_numbers.update((current_mark, target_mark, gain_mark))

    if seen_names != set(model_targets):
        missing = sorted(set(model_targets) - seen_names)
        extra = sorted(seen_names - set(model_targets))
        if missing:
            errors.append(f"target_claims is missing score model targets: {', '.join(missing)}")
        if extra:
            errors.append(f"target_claims includes unverified targets: {', '.join(extra)}")

    report_numbers = Counter(Decimal(match.group(1)) for match in SCORE_NUMBER_PATTERN.finditer(stage_goals))
    for number, count in report_numbers.items():
        if count > allowed_score_numbers[number]:
            errors.append(f"stage goals contain an unverified score value: {number} 分")

    for sentence in re.split(r"(?<=[。！？；\n])", stage_goals):
        if SCORE_NUMBER_PATTERN.search(sentence) and not any(
            excerpt in _normalise(sentence) for excerpt in target_excerpts
        ):
            errors.append("stage goals contain a score statement without a matching target claim")

    for name in full_score_names:
        for sentence in re.split(r"(?<=[。！？；\n])", stage_goals):
            if name in sentence and FULL_SCORE_GAIN_PATTERN.search(sentence):
                errors.append(f"full-score section {name} is written as an improvement target")


def _audit_diagnoses(
    claims: dict[str, Any],
    sections: dict[str, tuple[Decimal, Decimal]],
    report_text: str,
    errors: list[str],
) -> None:
    diagnoses = claims.get("diagnoses")
    if not isinstance(diagnoses, list) or not diagnoses:
        errors.append("diagnoses must contain at least one evidence-backed analysis claim")
        return
    for index, diagnosis in enumerate(diagnoses):
        label = f"diagnoses[{index}]"
        if not isinstance(diagnosis, dict):
            errors.append(f"{label} must be an object")
            continue
        section = _nonempty_text(diagnosis.get("section"), f"{label}.section", errors)
        evidence = _nonempty_text(diagnosis.get("evidence"), f"{label}.evidence", errors)
        excerpt = _nonempty_text(diagnosis.get("report_text"), f"{label}.report_text", errors)
        if section is not None and section not in sections:
            errors.append(f"diagnosis section is not in score model: {section}")
        if evidence is not None and len(_normalise(evidence)) < 8:
            errors.append(f"{label}.evidence is too short to support a diagnosis")
        if excerpt is not None and not _report_contains(report_text, excerpt):
            errors.append(f"diagnosis report_text for {section or index} is not present in the final report")


def audit_report_calibration(
    score_model: Any, claims: Any, report_text: Any
) -> dict[str, Any]:
    """Return blocking diagnostics for a finished report draft and its fact manifest."""
    result = _result()
    errors: list[str] = result["errors"]

    score_audit = audit_score_model(score_model)
    if not score_audit["numeric_report_allowed"]:
        errors.extend(f"score model: {error}" for error in score_audit["errors"])
        if not score_audit["errors"]:
            errors.append("score model does not authorize a numeric report")
        return result
    if not isinstance(score_model, dict):
        errors.append("score model must be a JSON object")
        return result
    if not isinstance(claims, dict):
        errors.append("report claims must be a JSON object")
        return result
    if not isinstance(report_text, str) or not report_text.strip():
        errors.append("final report must be non-empty Markdown text")
        return result

    student_name = _nonempty_text(claims.get("student_name"), "student_name", errors)
    report_title = _nonempty_text(claims.get("report_title"), "report_title", errors)
    output_filename = _nonempty_text(claims.get("output_filename"), "output_filename", errors)
    if student_name is not None:
        if report_title is not None and student_name not in report_title:
            errors.append("report_title must include student_name")
        if output_filename is not None and student_name not in output_filename:
            errors.append("output_filename must include student_name")
        if report_title is not None and not _report_contains(report_text, report_title):
            errors.append("report_title is not present in the final report")
    if output_filename is not None and not output_filename.lower().endswith(".docx"):
        errors.append("output_filename must end with .docx")

    sections: dict[str, tuple[Decimal, Decimal]] = {}
    for section in score_model["sections"]:
        sections[section["name"].strip()] = (
            Decimal(str(section["full_mark"])),
            Decimal(str(section["earned_mark"])),
        )
    total_full_mark = Decimal(str(score_model["total_full_mark"]))
    total_earned_mark = sum((earned for _, earned in sections.values()), Decimal("0"))

    _audit_score_table(
        claims, sections, total_full_mark, total_earned_mark, report_text, errors
    )
    stage_goals = _extract_stage_goals(report_text)
    if stage_goals is None:
        errors.append("final report is missing 五、阶段目标")
    else:
        _audit_targets(claims, score_model, sections, stage_goals, errors)
    _audit_diagnoses(claims, sections, report_text, errors)

    basis_statement = claims.get("scoring_basis_statement")
    if score_model["scoring_basis"] == "answer-key":
        statement = _nonempty_text(basis_statement, "scoring_basis_statement", errors)
        if statement is not None and not _report_contains(report_text, statement):
            errors.append("scoring_basis_statement is not present in the final report")
    elif basis_statement is not None:
        statement = _nonempty_text(basis_statement, "scoring_basis_statement", errors)
        if statement is not None and not _report_contains(report_text, statement):
            errors.append("scoring_basis_statement is not present in the final report")

    result["valid"] = not errors
    return result


def _load_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--score-model", required=True, type=Path)
    parser.add_argument("--claims", required=True, type=Path)
    parser.add_argument("--report", required=True, type=Path)
    parser.add_argument("--pretty", action="store_true")
    args = parser.parse_args()

    try:
        score_model = _load_json(args.score_model)
        claims = _load_json(args.claims)
        report_text = args.report.read_text(encoding="utf-8")
    except OSError as error:
        print(json.dumps({"valid": False, "errors": [str(error)]}, ensure_ascii=False), file=sys.stderr)
        return 2
    except json.JSONDecodeError as error:
        print(json.dumps({"valid": False, "errors": [f"invalid JSON: {error.msg}"]}, ensure_ascii=False), file=sys.stderr)
        return 2

    result = audit_report_calibration(score_model, claims, report_text)
    print(json.dumps(result, ensure_ascii=False, indent=2 if args.pretty else None))
    return 0 if result["valid"] else 2


if __name__ == "__main__":
    raise SystemExit(main())
