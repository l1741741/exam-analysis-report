#!/usr/bin/env python3
"""Validate a normalized exam score model before numeric report generation."""

from __future__ import annotations

import argparse
import json
import sys
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from pathlib import Path
from typing import Any


SCORING_BASES = {"marked", "answer-key", "insufficient"}
RATE_QUANTUM = Decimal("0.1")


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


def _as_output_number(value: Decimal) -> int | float:
    if value == value.to_integral_value():
        return int(value)
    return float(value)


def _base_result() -> dict[str, Any]:
    return {
        "valid": False,
        "numeric_report_allowed": False,
        "computed_total": None,
        "computed_full_mark": None,
        "section_rates": {},
        "errors": [],
        "warnings": [],
    }


def audit_score_model(model: Any) -> dict[str, Any]:
    """Return score-model diagnostics without raising for user-supplied data."""
    result = _base_result()
    errors: list[str] = result["errors"]
    warnings: list[str] = result["warnings"]

    if not isinstance(model, dict):
        errors.append("score model must be a JSON object")
        return result

    scoring_basis = model.get("scoring_basis")
    if scoring_basis not in SCORING_BASES:
        errors.append("scoring_basis must be marked, answer-key, or insufficient")
        return result

    sections = model.get("sections", [])
    targets = model.get("targets", [])
    if not isinstance(sections, list):
        errors.append("sections must be a list")
        return result
    if not isinstance(targets, list):
        errors.append("targets must be a list")
        return result

    if scoring_basis == "insufficient":
        if "reported_total" in model:
            errors.append("insufficient scoring_basis cannot include reported_total")
        if sections:
            errors.append("insufficient scoring_basis cannot include scored sections")
        if targets:
            errors.append("insufficient scoring_basis cannot include targets")
        result["valid"] = not errors
        warnings.append("scoring_basis is insufficient; numeric reporting is not authorized")
        return result

    total_full_mark = _as_decimal(model.get("total_full_mark"), "total_full_mark", errors)
    if total_full_mark is not None and total_full_mark <= 0:
        errors.append("total_full_mark must be greater than zero")
    if not sections:
        errors.append("marked and answer-key models require at least one scored section")

    section_marks: dict[str, tuple[Decimal, Decimal]] = {}
    earned_total = Decimal("0")
    full_total = Decimal("0")
    for index, section in enumerate(sections):
        label = f"sections[{index}]"
        if not isinstance(section, dict):
            errors.append(f"{label} must be an object")
            continue
        name = section.get("name")
        if not isinstance(name, str) or not name.strip():
            errors.append(f"{label}.name must be a non-empty string")
            continue
        name = name.strip()
        if name in section_marks:
            errors.append(f"section name must be unique: {name}")
            continue
        full_mark = _as_decimal(section.get("full_mark"), f"{label}.full_mark", errors)
        earned_mark = _as_decimal(section.get("earned_mark"), f"{label}.earned_mark", errors)
        if full_mark is None or earned_mark is None:
            continue
        if full_mark <= 0:
            errors.append(f"{label}.full_mark must be greater than zero")
            continue
        if earned_mark < 0 or earned_mark > full_mark:
            errors.append(f"{label}.earned_mark must be between zero and full_mark")
            continue
        section_marks[name] = (full_mark, earned_mark)
        full_total += full_mark
        earned_total += earned_mark
        result["section_rates"][name] = float(
            (earned_mark / full_mark * Decimal("100")).quantize(RATE_QUANTUM, rounding=ROUND_HALF_UP)
        )

    result["computed_total"] = _as_output_number(earned_total)
    result["computed_full_mark"] = _as_output_number(full_total)

    if total_full_mark is not None and full_total != total_full_mark:
        errors.append(
            f"section full marks total {_as_output_number(full_total)} does not equal total_full_mark "
            f"{_as_output_number(total_full_mark)}"
        )

    if "reported_total" in model:
        reported_total = _as_decimal(model.get("reported_total"), "reported_total", errors)
        if reported_total is not None:
            if reported_total < 0:
                errors.append("reported_total must not be negative")
            if total_full_mark is not None and reported_total > total_full_mark:
                errors.append("reported_total must not exceed total_full_mark")
            if reported_total != earned_total:
                errors.append(
                    f"reported_total {_as_output_number(reported_total)} does not equal computed total "
                    f"{_as_output_number(earned_total)}"
                )

    target_names: set[str] = set()
    for index, target in enumerate(targets):
        label = f"targets[{index}]"
        if not isinstance(target, dict):
            errors.append(f"{label} must be an object")
            continue
        name = target.get("name")
        if not isinstance(name, str) or not name.strip():
            errors.append(f"{label}.name must be a non-empty string")
            continue
        name = name.strip()
        if name in target_names:
            errors.append(f"target name must be unique: {name}")
            continue
        target_names.add(name)
        if name not in section_marks:
            errors.append(f"target name does not match a scored section: {name}")
            continue
        target_mark = _as_decimal(target.get("target_mark"), f"{label}.target_mark", errors)
        gain_mark = _as_decimal(target.get("gain_mark"), f"{label}.gain_mark", errors)
        if target_mark is None or gain_mark is None:
            continue
        full_mark, current_mark = section_marks[name]
        if target_mark < current_mark:
            errors.append(f"target_mark for {name} must not be below the current mark")
        if target_mark > full_mark:
            errors.append(
                f"target_mark for {name} exceeds section full_mark {_as_output_number(full_mark)}"
            )
        available_gain = full_mark - current_mark
        if gain_mark < 0:
            errors.append(f"gain_mark for {name} must not be negative")
        if gain_mark > available_gain:
            errors.append(
                f"gain_mark for {name} exceeds available gain {_as_output_number(available_gain)}"
            )
        if target_mark != current_mark + gain_mark:
            errors.append(
                f"target_mark for {name} must equal current mark plus gain_mark"
            )

    result["valid"] = not errors
    result["numeric_report_allowed"] = result["valid"]
    if scoring_basis == "answer-key":
        warnings.append("numeric scoring is based on the supplied answer key or rubric")
    return result


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", required=True, type=Path, help="Path to a normalized score-model JSON file")
    parser.add_argument("--pretty", action="store_true", help="Indent JSON output")
    args = parser.parse_args()

    try:
        model = json.loads(args.input.read_text(encoding="utf-8"))
    except OSError as error:
        print(json.dumps({"valid": False, "errors": [str(error)]}, ensure_ascii=False), file=sys.stderr)
        return 2
    except json.JSONDecodeError as error:
        print(json.dumps({"valid": False, "errors": [f"invalid JSON: {error.msg}"]}, ensure_ascii=False), file=sys.stderr)
        return 2

    result = audit_score_model(model)
    print(json.dumps(result, ensure_ascii=False, indent=2 if args.pretty else None))
    return 0 if result["numeric_report_allowed"] else 2


if __name__ == "__main__":
    raise SystemExit(main())
