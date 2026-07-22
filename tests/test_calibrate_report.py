import sys
import unittest
from copy import deepcopy
from pathlib import Path


SKILL_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SKILL_ROOT / "scripts"))

from calibrate_report import audit_report_calibration


def valid_score_model():
    return {
        "scoring_basis": "marked",
        "total_full_mark": 26,
        "reported_total": 19,
        "sections": [
            {"name": "阅读", "full_mark": 18, "earned_mark": 11},
            {"name": "默写", "full_mark": 8, "earned_mark": 8},
        ],
        "targets": [
            {"name": "阅读", "target_mark": 14, "gain_mark": 3},
            {"name": "默写", "target_mark": 8, "gain_mark": 0},
        ],
    }


def valid_claims():
    return {
        "student_name": "王子妍",
        "report_title": "王子妍 — 高一语文期末练习试卷分析报告",
        "output_filename": "王子妍 — 高一语文期末练习试卷分析报告.docx",
        "score_table": [
            {
                "name": "阅读",
                "full_mark": 18,
                "earned_mark": 11,
                "lost_mark": 7,
                "score_rate": 61.1,
                "report_text": "| 阅读 | 18 | 11 | 61.1% | 7 |",
            },
            {
                "name": "默写",
                "full_mark": 8,
                "earned_mark": 8,
                "lost_mark": 0,
                "score_rate": 100.0,
                "report_text": "| 默写 | 8 | 8 | 100.0% | 0 |",
            },
        ],
        "total_row": {
            "full_mark": 26,
            "earned_mark": 19,
            "lost_mark": 7,
            "score_rate": 73.1,
            "report_text": "| 合计 | 26 | 19 | 73.1% | 7 |",
        },
        "target_claims": [
            {
                "name": "阅读",
                "kind": "gain",
                "current_mark": 11,
                "target_mark": 14,
                "gain_mark": 3,
                "report_text": "阅读板块由 11 分提高到 14 分，增加 3 分。",
            },
            {
                "name": "默写",
                "kind": "maintenance",
                "current_mark": 8,
                "target_mark": 8,
                "gain_mark": 0,
                "report_text": "默写继续保持满分得分。",
            },
        ],
        "diagnoses": [
            {
                "section": "阅读",
                "evidence": "阅读主观题的评分显示，答题依据没有展开。",
                "report_text": "阅读题失分主要在答题依据没有展开。",
            }
        ],
    }


def valid_report_text():
    return """# 王子妍 — 高一语文期末练习试卷分析报告

## 二、得分分析

| 板块 | 满分 | 得分 | 得分率 | 本次失分 |
| --- | ---: | ---: | ---: | ---: |
| 阅读 | 18 | 11 | 61.1% | 7 |
| 默写 | 8 | 8 | 100.0% | 0 |
| 合计 | 26 | 19 | 73.1% | 7 |

## 三、各板块分析

阅读题失分主要在答题依据没有展开。

## 五、阶段目标

1. 阅读板块由 11 分提高到 14 分，增加 3 分。
2. 默写继续保持满分得分。
"""


class ReportCalibrationTests(unittest.TestCase):
    def test_accepts_a_report_that_matches_the_score_model(self):
        result = audit_report_calibration(valid_score_model(), valid_claims(), valid_report_text())

        self.assertTrue(result["valid"])
        self.assertEqual(result["errors"], [])

    def test_rejects_a_full_score_section_claiming_extra_points(self):
        claims = valid_claims()
        claims["target_claims"][1] = {
            "name": "默写",
            "kind": "gain",
            "current_mark": 8,
            "target_mark": 8,
            "gain_mark": 3,
            "report_text": "默写至少多拿 3 分。",
        }
        report = valid_report_text().replace("默写继续保持满分得分。", "默写至少多拿 3 分。")

        result = audit_report_calibration(valid_score_model(), claims, report)

        self.assertFalse(result["valid"])
        self.assertIn("默写", " ".join(result["errors"]))

    def test_rejects_a_score_table_that_disagrees_with_the_model(self):
        claims = valid_claims()
        claims["score_table"][0]["earned_mark"] = 12

        result = audit_report_calibration(valid_score_model(), claims, valid_report_text())

        self.assertFalse(result["valid"])
        self.assertIn("score_table", " ".join(result["errors"]))

    def test_requires_answer_key_disclosure_in_the_final_report(self):
        model = valid_score_model()
        model["scoring_basis"] = "answer-key"
        del model["reported_total"]

        result = audit_report_calibration(model, valid_claims(), valid_report_text())

        self.assertFalse(result["valid"])
        self.assertIn("scoring_basis_statement", " ".join(result["errors"]))

    def test_rejects_a_title_or_file_name_without_the_student_name(self):
        claims = valid_claims()
        claims["report_title"] = "高一语文期末练习试卷分析报告"
        claims["output_filename"] = "高一语文期末练习试卷分析报告.docx"

        result = audit_report_calibration(valid_score_model(), claims, valid_report_text())

        self.assertFalse(result["valid"])
        self.assertIn("student_name", " ".join(result["errors"]))

    def test_rejects_an_extra_stage_goal_with_a_reused_score_value(self):
        report = valid_report_text().replace(
            "2. 默写继续保持满分得分。",
            "2. 作文至少多拿 8 分。\n3. 默写继续保持满分得分。",
        )

        result = audit_report_calibration(valid_score_model(), valid_claims(), report)

        self.assertFalse(result["valid"])
        self.assertIn("target claim", " ".join(result["errors"]))


if __name__ == "__main__":
    unittest.main()
