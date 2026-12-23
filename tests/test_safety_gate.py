from copy import deepcopy
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from scripts.safety_gate import (
    REQUIRED_MECHANICAL_CHECKS,
    REQUIRED_SEATED_CHECKS,
    REQUIRED_VISIBILITY_CHECKS,
    evaluate_safety_log,
    load_safety_log,
    render_safety_report,
)

ROOT = Path(__file__).resolve().parents[1]
SYNTHETIC_LOG = ROOT / "tests" / "fixtures" / "synthetic-safety-log.json"


class SafetyGateTests(unittest.TestCase):
    def setUp(self):
        self.valid_payload = {
            "revision": "R1-A5",
            "inspector": "QC Engineer",
            "date": "2026-09-02",
            "mechanical_checks": {
                "no_added_material_in_eye_corridor": True,
                "exterior_seams_and_knots": True,
                "unmodified_faceguard_structure": True,
                "no_hazardous_fasteners": True,
                "flip_up_cycles_20_without_catching": True,
                "secure_strap_attachment": True,
            },
            "visibility_checks": {
                "phone_text_legible_each_eye": True,
                "finger_count_at_1m_3m_and_periphery": True,
                "floor_objects_visible_1m_2m": True,
                "extreme_gaze_no_intrusion": True,
                "normal_removal_without_snag": True,
            },
            "seated_wear_tests": {
                "one_minute_seated_symptom_free": True,
                "ten_minute_seated_symptom_free": True,
                "reported_symptoms": [],
            },
        }

    def test_complete_passing_safety_log(self):
        res = evaluate_safety_log(self.valid_payload)
        self.assertTrue(res["safety_gate_passed"])
        self.assertEqual(len(res["failures"]), 0)
        report = render_safety_report(res)
        self.assertIn("Safety Gate Evaluation: PASS", report)
        self.assertIn("CLEARED FOR TESTING", report)

    def test_mechanical_failure_blocks_gate(self):
        payload = dict(self.valid_payload)
        payload["mechanical_checks"] = dict(self.valid_payload["mechanical_checks"])
        payload["mechanical_checks"]["flip_up_cycles_20_without_catching"] = False

        res = evaluate_safety_log(payload)
        self.assertFalse(res["safety_gate_passed"])
        self.assertTrue(any("flip_up_cycles" in f for f in res["failures"]))
        report = render_safety_report(res)
        self.assertIn("REJECTED - DO NOT TEST", report)

    def test_visibility_failure_blocks_gate(self):
        payload = dict(self.valid_payload)
        payload["visibility_checks"] = dict(self.valid_payload["visibility_checks"])
        payload["visibility_checks"]["extreme_gaze_no_intrusion"] = False

        res = evaluate_safety_log(payload)
        self.assertFalse(res["safety_gate_passed"])
        self.assertTrue(any("extreme_gaze" in f for f in res["failures"]))

    def test_symptom_blocks_gate(self):
        payload = dict(self.valid_payload)
        payload["seated_wear_tests"] = {
            "one_minute_seated_symptom_free": True,
            "ten_minute_seated_symptom_free": False,
            "reported_symptoms": ["mild eye strain", "headache"],
        }

        res = evaluate_safety_log(payload)
        self.assertFalse(res["safety_gate_passed"])
        self.assertTrue(any("Reported wearer symptoms detected" in f for f in res["failures"]))

    def assert_rejected(self, payload):
        res = evaluate_safety_log(payload)
        self.assertFalse(res["safety_gate_passed"])
        self.assertTrue(res["failures"])
        self.assertIn("REJECTED - DO NOT TEST", render_safety_report(res))

    def test_each_check_accepts_only_json_true(self):
        sections = {
            "mechanical_checks": REQUIRED_MECHANICAL_CHECKS,
            "visibility_checks": REQUIRED_VISIBILITY_CHECKS,
            "seated_wear_tests": REQUIRED_SEATED_CHECKS,
        }
        for section, checks in sections.items():
            for check in checks:
                for value in ("false", "true", 1, 1.0, None, [True], {"ok": True}):
                    with self.subTest(check=check, value=value):
                        payload = deepcopy(self.valid_payload)
                        payload[section][check] = value
                        self.assert_rejected(payload)
                with self.subTest(check=check, value="missing"):
                    payload = deepcopy(self.valid_payload)
                    del payload[section][check]
                    self.assert_rejected(payload)

    def test_symptoms_must_be_an_empty_list(self):
        for value in (None, "", False, 0, {}, "none", [""]):
            with self.subTest(value=value):
                payload = deepcopy(self.valid_payload)
                payload["seated_wear_tests"]["reported_symptoms"] = value
                self.assert_rejected(payload)
        payload = deepcopy(self.valid_payload)
        del payload["seated_wear_tests"]["reported_symptoms"]
        self.assert_rejected(payload)

    def test_identity_fields_must_be_text(self):
        for field in ("revision", "inspector", "date"):
            for value in (None, "", "  ", 0, True, [], ["x"]):
                with self.subTest(field=field, value=value):
                    self.assert_rejected({**self.valid_payload, field: value})
            with self.subTest(field=field, value="missing"):
                payload = deepcopy(self.valid_payload)
                del payload[field]
                self.assert_rejected(payload)

    def test_sections_and_log_must_be_objects(self):
        for section in ("mechanical_checks", "visibility_checks", "seated_wear_tests"):
            for value in (None, True, "true", [], [True]):
                with self.subTest(section=section, value=value):
                    self.assert_rejected({**self.valid_payload, section: value})
            with self.subTest(section=section, value="missing"):
                payload = deepcopy(self.valid_payload)
                del payload[section]
                self.assert_rejected(payload)
        for log in (None, True, "true", [], [self.valid_payload]):
            with self.subTest(log=log):
                self.assert_rejected(log)

    def test_command_rejects_text_values(self):
        payload = deepcopy(self.valid_payload)
        payload["mechanical_checks"] = dict.fromkeys(REQUIRED_MECHANICAL_CHECKS, "false")
        with tempfile.TemporaryDirectory() as tmpdir:
            log_path = Path(tmpdir) / "log.json"
            log_path.write_text(json.dumps(payload), encoding="utf-8")
            result = subprocess.run(
                [sys.executable, "scripts/safety_gate.py", str(log_path)],
                cwd=ROOT, capture_output=True, text=True,
            )
        self.assertEqual(result.returncode, 1, result.stderr)
        self.assertIn("REJECTED - DO NOT TEST", result.stdout)

    def test_synthetic_fixture_is_never_cleared(self):
        res = evaluate_safety_log(load_safety_log(SYNTHETIC_LOG))
        self.assertTrue(res["checks_satisfied"])
        self.assertTrue(res["synthetic"])
        self.assertFalse(res["safety_gate_passed"])
        report = render_safety_report(res)
        self.assertIn("SYNTHETIC TEST DATA", report)
        self.assertNotIn("PASS", report)
        self.assertNotIn("CLEARED FOR TESTING", report)

    def test_synthetic_label_blocks_gate_without_the_flag(self):
        payload = {**self.valid_payload, "inspector": "SYNTHETIC - no inspector"}
        self.assertFalse(evaluate_safety_log(payload)["safety_gate_passed"])

    def test_empty_template_is_rejected_as_a_real_log(self):
        res = evaluate_safety_log(load_safety_log(ROOT / "templates" / "safety-log.json"))
        self.assertFalse(res["synthetic"])
        self.assertFalse(res["safety_gate_passed"])
        self.assertEqual(len(res["failures"]), 16)

    def test_command_exits_with_synthetic_code(self):
        for command in (["scripts/safety_gate.py"], ["-m", "scripts.safety_gate"]):
            for options in ([], ["--json"]):
                result = subprocess.run(
                    [sys.executable, *command, str(SYNTHETIC_LOG), *options],
                    cwd=ROOT, capture_output=True, text=True,
                )
                self.assertEqual(result.returncode, 2, result.stderr)
                self.assertNotIn("PASS", result.stdout)
                self.assertNotIn('"safety_gate_passed": true', result.stdout)


if __name__ == "__main__":
    unittest.main()
