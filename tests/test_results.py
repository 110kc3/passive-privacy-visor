from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from scripts.evaluate_results import (
    REQUIRED_MATRIX_IDS,
    evaluate_results,
    load_results_csv,
    parse_bool,
    render_report,
)

ROOT = Path(__file__).resolve().parents[1]
SYNTHETIC_RESULTS = ROOT / "tests" / "fixtures" / "synthetic-results.csv"


class EvaluateResultsTests(unittest.TestCase):
    def test_parse_bool(self):
        self.assertTrue(parse_bool("true"))
        self.assertTrue(parse_bool("True"))
        self.assertTrue(parse_bool("1"))
        self.assertTrue(parse_bool("pass"))
        self.assertFalse(parse_bool("false"))
        self.assertFalse(parse_bool("0"))
        self.assertFalse(parse_bool(""))

    def test_complete_passing_matrix(self):
        rows = []
        for tid in REQUIRED_MATRIX_IDS:
            rows.append({
                "test_id": tid,
                "baseline_or_visor": "baseline",
                "visibility_pass": "true",
                "comfort_pass": "true",
                "landmark_disruption_0_to_3": "0",
            })
            rows.append({
                "test_id": tid,
                "baseline_or_visor": "visor",
                "visibility_pass": "true",
                "comfort_pass": "true",
                "landmark_disruption_0_to_3": "2",
            })

        summary = evaluate_results(rows, min_score_target=2.0)
        self.assertTrue(summary["gate_passed"])
        self.assertEqual(summary["average_disruption_score"], 2.0)
        self.assertEqual(len(summary["missing_matrix_ids"]), 0)
        self.assertEqual(len(summary["unpaired_test_ids"]), 0)
        self.assertEqual(len(summary["safety_failures"]), 0)

        report = render_report(summary)
        self.assertIn("Acceptance Gate Evaluation: PASS", report)

    def test_missing_matrix_ids_and_unpaired(self):
        rows = [
            {
                "test_id": "D1",
                "baseline_or_visor": "visor",
                "visibility_pass": "true",
                "comfort_pass": "true",
                "landmark_disruption_0_to_3": "3",
            }
        ]
        summary = evaluate_results(rows, min_score_target=2.0)
        self.assertFalse(summary["gate_passed"])
        self.assertIn("D2", summary["missing_matrix_ids"])
        self.assertIn("D1", summary["unpaired_test_ids"])

    def test_safety_check_failure(self):
        rows = []
        for tid in REQUIRED_MATRIX_IDS:
            rows.append({
                "test_id": tid,
                "baseline_or_visor": "baseline",
                "visibility_pass": "true",
                "comfort_pass": "true",
            })
            rows.append({
                "test_id": tid,
                "baseline_or_visor": "visor",
                "visibility_pass": "false" if tid == "D1" else "true",
                "comfort_pass": "true",
                "landmark_disruption_0_to_3": "3",
            })

        summary = evaluate_results(rows, min_score_target=2.0)
        self.assertFalse(summary["gate_passed"])
        self.assertEqual(len(summary["safety_failures"]), 1)
        self.assertEqual(summary["safety_failures"][0]["test_id"], "D1")

    def scored_matrix(self, visor_scores):
        rows = []
        for tid, visor_score in zip(REQUIRED_MATRIX_IDS, visor_scores, strict=True):
            for kind, score in (("baseline", "0"), ("visor", visor_score)):
                rows.append({
                    "test_id": tid,
                    "baseline_or_visor": kind,
                    "visibility_pass": "true",
                    "comfort_pass": "true",
                    "landmark_disruption_0_to_3": score,
                })
        return rows

    def test_blank_visor_scores_block_acceptance(self):
        for visor_scores in (["3", *[""] * 7], [*["3"] * 7, "  "]):
            with self.subTest(visor_scores=visor_scores):
                summary = evaluate_results(self.scored_matrix(visor_scores))
                self.assertFalse(summary["gate_passed"])
                self.assertIn("M1", summary["missing_score_test_ids"])
                report = render_report(summary)
                self.assertIn("Acceptance Gate Evaluation: FAIL", report)
                self.assertIn("Visor trials without a score", report)

    def test_missing_score_column_blocks_acceptance(self):
        rows = self.scored_matrix(["3"] * 8)
        for row in rows:
            del row["landmark_disruption_0_to_3"]
        summary = evaluate_results(rows, min_score_target=0.0)
        self.assertFalse(summary["gate_passed"])
        self.assertEqual(summary["missing_score_test_ids"], list(REQUIRED_MATRIX_IDS))

    def test_short_csv_row_counts_as_a_missing_score(self):
        rows = self.scored_matrix(["3"] * 8)
        header = list(rows[0])
        lines = [",".join(header), *(",".join(row.values()) for row in rows)]
        lines[-1] = lines[-1].rsplit(",", 1)[0]
        with tempfile.TemporaryDirectory() as tmpdir:
            csv_path = Path(tmpdir) / "short.csv"
            csv_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
            summary = evaluate_results(load_results_csv(csv_path))
        self.assertFalse(summary["gate_passed"])
        self.assertEqual(summary["missing_score_test_ids"], ["M1"])

    def test_load_results_csv(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            csv_path = Path(tmpdir) / "test.csv"
            csv_path.write_text(
                "test_id,baseline_or_visor,visibility_pass,comfort_pass,landmark_disruption_0_to_3\n"
                "D1,visor,true,true,2\n",
                encoding="utf-8",
            )
            rows = load_results_csv(csv_path)
            self.assertEqual(len(rows), 1)
            self.assertEqual(rows[0]["test_id"], "D1")

    def test_synthetic_fixture_is_never_accepted(self):
        rows = load_results_csv(SYNTHETIC_RESULTS)
        self.assertEqual(len(rows), 16)
        for row in rows:
            self.assertEqual(row["synthetic"], "true")
            self.assertEqual(row["date"], "SYNTHETIC")
        summary = evaluate_results(rows, min_score_target=2.0)
        self.assertTrue(summary["criteria_satisfied"])
        self.assertTrue(summary["synthetic"])
        self.assertFalse(summary["gate_passed"])
        report = render_report(summary)
        self.assertIn("SYNTHETIC TEST DATA", report)
        self.assertNotIn("PASS", report)

    def test_one_synthetic_row_blocks_acceptance(self):
        rows = load_results_csv(SYNTHETIC_RESULTS)
        real_rows = [{**row, "synthetic": "", "date": "x", "build_revision": "x"} for row in rows]
        self.assertTrue(evaluate_results(real_rows)["gate_passed"])
        self.assertFalse(evaluate_results([*real_rows[1:], rows[0]])["gate_passed"])

    def test_command_exits_with_synthetic_code(self):
        for command in (["scripts/evaluate_results.py"], ["-m", "scripts.evaluate_results"]):
            result = subprocess.run(
                [sys.executable, *command, str(SYNTHETIC_RESULTS)],
                cwd=ROOT, capture_output=True, text=True,
            )
            self.assertEqual(result.returncode, 2, result.stderr)
            self.assertNotIn("PASS", result.stdout)


if __name__ == "__main__":
    unittest.main()
