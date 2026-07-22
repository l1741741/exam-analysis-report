import sys
import unittest
from pathlib import Path


SKILL_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SKILL_ROOT / "scripts"))

from check_scores import audit_score_model


def valid_marked_model():
    return {
        "scoring_basis": "marked",
        "total_full_mark": 150,
        "reported_total": 104,
        "sections": [
            {"name": "客观选择题", "full_mark": 39, "earned_mark": 33},
            {"name": "阅读", "full_mark": 18, "earned_mark": 11},
            {"name": "默写", "full_mark": 8, "earned_mark": 8},
            {"name": "整本书阅读", "full_mark": 10, "earned_mark": 5},
            {"name": "散文与语言运用", "full_mark": 15, "earned_mark": 7},
            {"name": "微写作", "full_mark": 10, "earned_mark": 4},
            {"name": "作文", "full_mark": 50, "earned_mark": 36},
        ],
        "targets": [
            {"name": "客观选择题", "target_mark": 36, "gain_mark": 3},
            {"name": "默写", "target_mark": 8, "gain_mark": 0},
        ],
    }


class ScoreAuditTests(unittest.TestCase):
    def test_accepts_reconciled_marked_scores(self):
        result = audit_score_model(valid_marked_model())

        self.assertTrue(result["valid"])
        self.assertTrue(result["numeric_report_allowed"])
        self.assertEqual(result["computed_total"], 104.0)
        self.assertEqual(result["computed_full_mark"], 150.0)
        self.assertEqual(result["section_rates"]["客观选择题"], 84.6)

    def test_rejects_reported_total_mismatch(self):
        model = valid_marked_model()
        model["reported_total"] = 105

        result = audit_score_model(model)

        self.assertFalse(result["valid"])
        self.assertFalse(result["numeric_report_allowed"])
        self.assertIn("reported_total", " ".join(result["errors"]))

    def test_rejects_section_score_above_full_mark(self):
        model = valid_marked_model()
        model["sections"][0]["earned_mark"] = 40

        result = audit_score_model(model)

        self.assertFalse(result["valid"])
        self.assertIn("earned_mark", " ".join(result["errors"]))

    def test_rejects_full_score_section_gain_target(self):
        model = valid_marked_model()
        model["targets"][1]["gain_mark"] = 3

        result = audit_score_model(model)

        self.assertFalse(result["valid"])
        self.assertFalse(result["numeric_report_allowed"])
        self.assertIn("默写", " ".join(result["errors"]))

    def test_rejects_gain_that_does_not_match_target_mark(self):
        model = valid_marked_model()
        model["targets"][0]["gain_mark"] = 2

        result = audit_score_model(model)

        self.assertFalse(result["valid"])
        self.assertIn("gain_mark", " ".join(result["errors"]))

    def test_allows_answer_key_scoring_without_reported_total(self):
        model = valid_marked_model()
        model["scoring_basis"] = "answer-key"
        del model["reported_total"]

        result = audit_score_model(model)

        self.assertTrue(result["valid"])
        self.assertTrue(result["numeric_report_allowed"])
        self.assertEqual(result["computed_total"], 104.0)

    def test_blocks_numeric_reporting_when_evidence_is_insufficient(self):
        result = audit_score_model(
            {
                "scoring_basis": "insufficient",
                "sections": [],
            }
        )

        self.assertTrue(result["valid"])
        self.assertFalse(result["numeric_report_allowed"])
        self.assertIn("insufficient", " ".join(result["warnings"]))

    def test_rejects_scores_inside_an_insufficient_model(self):
        result = audit_score_model(
            {
                "scoring_basis": "insufficient",
                "reported_total": 57,
                "sections": [{"name": "总分", "full_mark": 100, "earned_mark": 57}],
            }
        )

        self.assertFalse(result["valid"])
        self.assertFalse(result["numeric_report_allowed"])
        self.assertIn("insufficient", " ".join(result["errors"]))


if __name__ == "__main__":
    unittest.main()
