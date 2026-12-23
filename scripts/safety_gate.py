#!/usr/bin/env python3
"""Evaluate passive privacy visor safety gates and mechanical checklists.

Validates mechanical inspection, wearer visibility checks, and seated wear
duration tests prior to camera recording sessions per docs/safety.md.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from scripts.synthetic_data import SYNTHETIC_EXIT_CODE, is_marked_synthetic

REQUIRED_MECHANICAL_CHECKS = (
    "no_added_material_in_eye_corridor",
    "exterior_seams_and_knots",
    "unmodified_faceguard_structure",
    "no_hazardous_fasteners",
    "flip_up_cycles_20_without_catching",
    "secure_strap_attachment",
)

REQUIRED_VISIBILITY_CHECKS = (
    "phone_text_legible_each_eye",
    "finger_count_at_1m_3m_and_periphery",
    "floor_objects_visible_1m_2m",
    "extreme_gaze_no_intrusion",
    "normal_removal_without_snag",
)

REQUIRED_SEATED_CHECKS = (
    "one_minute_seated_symptom_free",
    "ten_minute_seated_symptom_free",
)


def load_safety_log(path: Path) -> dict[str, Any]:
    """Read safety inspection record from a JSON file."""
    with path.open(encoding="utf-8") as handle:
        return json.load(handle)


def read_required_text(data: dict[str, Any], field: str, failures: list[str]) -> str:
    value = data.get(field)
    if not isinstance(value, str) or not value.strip():
        failures.append(f"Missing or empty '{field}'")
        return ""
    return value.strip()


def read_section(data: dict[str, Any], name: str, failures: list[str]) -> dict[str, Any]:
    section = data.get(name, {})
    if not isinstance(section, dict):
        failures.append(f"'{name}' must be a dictionary")
        return {}
    return section


def require_checks(
    section: dict[str, Any], checks: tuple[str, ...], label: str, failures: list[str]
) -> None:
    for check in checks:
        if section.get(check) is not True:
            failures.append(f"{label} failed: '{check}'")


def require_no_symptoms(seated: dict[str, Any], failures: list[str]) -> None:
    symptoms = seated.get("reported_symptoms")
    if not isinstance(symptoms, list):
        failures.append("'reported_symptoms' must be a list; use [] when there are no symptoms")
    elif symptoms:
        failures.append(f"Reported wearer symptoms detected: {symptoms}")


def evaluate_safety_log(log: Any) -> dict[str, Any]:
    """Evaluate safety inspection data against safety gate rules.

    Checks:
    - Revision, inspector, and date are present.
    - All required mechanical checks are true.
    - All required visibility checks are true.
    - All seated duration tests are true and reported symptoms list is empty.
    """
    failures: list[str] = []
    data = log if isinstance(log, dict) else {}
    if not isinstance(log, dict):
        failures.append("The safety log must be a JSON object")

    revision = read_required_text(data, "revision", failures)
    inspector = read_required_text(data, "inspector", failures)
    date_str = read_required_text(data, "date", failures)

    mechanical = read_section(data, "mechanical_checks", failures)
    require_checks(mechanical, REQUIRED_MECHANICAL_CHECKS, "Mechanical check", failures)

    visibility = read_section(data, "visibility_checks", failures)
    require_checks(visibility, REQUIRED_VISIBILITY_CHECKS, "Visibility check", failures)

    seated = read_section(data, "seated_wear_tests", failures)
    require_checks(seated, REQUIRED_SEATED_CHECKS, "Seated duration check", failures)
    require_no_symptoms(seated, failures)

    synthetic = is_marked_synthetic(data, ("revision", "inspector", "date"))
    checks_satisfied = len(failures) == 0

    return {
        "revision": revision,
        "inspector": inspector,
        "date": date_str,
        "synthetic": synthetic,
        "checks_satisfied": checks_satisfied,
        "safety_gate_passed": checks_satisfied and not synthetic,
        "failures": failures,
    }


def render_synthetic_report(summary: dict[str, Any]) -> str:
    return "\n".join([
        "=== SYNTHETIC TEST DATA - NO SAFETY RESULT ===",
        "This log is invented. No visor was built, inspected or worn.",
        f"Evaluator check only: {len(summary['failures'])} rule violations found in the invented values.",
        "Result:    NOT CLEARED - DO NOT USE AS EVIDENCE",
    ])


def render_safety_report(summary: dict[str, Any]) -> str:
    """Render human-readable text report for safety gate evaluation."""
    if summary["synthetic"]:
        return render_synthetic_report(summary)
    status = "PASS" if summary["safety_gate_passed"] else "FAIL"
    lines = [
        f"=== Safety Gate Evaluation: {status} ===",
        f"Revision:  {summary.get('revision', 'N/A')}",
        f"Inspector: {summary.get('inspector', 'N/A')}",
        f"Date:      {summary.get('date', 'N/A')}",
        f"Result:    {'CLEARED FOR TESTING' if summary['safety_gate_passed'] else 'REJECTED - DO NOT TEST'}",
    ]
    if summary["failures"]:
        lines.append("Failures:")
        for f in summary["failures"]:
            lines.append(f"  - {f}")
    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser(description="Evaluate passive privacy visor safety gates.")
    parser.add_argument("log_file", type=Path, help="Path to safety inspection JSON log")
    parser.add_argument("--json", action="store_true", help="Print output as JSON")

    args = parser.parse_args()

    data = load_safety_log(args.log_file)
    summary = evaluate_safety_log(data)

    if args.json:
        print(json.dumps(summary, indent=2))
    else:
        print(render_safety_report(summary))

    if summary["synthetic"]:
        raise SystemExit(SYNTHETIC_EXIT_CODE)
    if not summary["safety_gate_passed"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
