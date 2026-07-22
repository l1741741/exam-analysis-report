# Final Report Calibration Gate

Run this gate after the report Markdown is complete and before generating the Word file. This is a second, independent check of the finished wording, not a repeat of drafting.

## Required Inputs

1. A passing score model from `check_scores.py`.
2. The final report Markdown. Do not calibrate an outline or an earlier draft.
3. A report-facts JSON file extracted from that final Markdown.

Use this command:

```bash
python3 scripts/calibrate_report.py \
  --score-model /path/to/score-model.json \
  --claims /path/to/report-facts.json \
  --report /path/to/final-report.md \
  --pretty
```

Do not generate the `.docx` until the command returns exit code `0`.

## Report-Facts Shape

```json
{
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
      "report_text": "| 阅读 | 18 | 11 | 61.1% | 7 |"
    }
  ],
  "total_row": {
    "full_mark": 150,
    "earned_mark": 104,
    "lost_mark": 46,
    "score_rate": 69.3,
    "report_text": "| 合计 | 150 | 104 | 69.3% | 46 |"
  },
  "target_claims": [
    {
      "name": "阅读",
      "kind": "gain",
      "current_mark": 11,
      "target_mark": 14,
      "gain_mark": 3,
      "report_text": "阅读板块由 11 分提高到 14 分，增加 3 分。"
    },
    {
      "name": "默写",
      "kind": "maintenance",
      "current_mark": 8,
      "target_mark": 8,
      "gain_mark": 0,
      "report_text": "默写继续保持满分得分。"
    }
  ],
  "diagnoses": [
    {
      "section": "阅读",
      "evidence": "阅读主观题的评分显示，答题依据没有展开。",
      "report_text": "阅读题失分主要在答题依据没有展开。"
    }
  ],
  "scoring_basis_statement": "本报告的得分核对以提供的参考答案为依据。"
}
```

- `score_table` must cover every section in the score model exactly once.
- `target_claims` must cover every target in the score model exactly once.
- `report_text` fields are copied from the final Markdown, so the calibration checks the actual drafted wording rather than an earlier intention.
- For `answer-key`, `scoring_basis_statement` is required and must appear in the report. Omit it for `marked` unless it is used in the report.

## Independent Second Reading

After the script passes, read the final Markdown again using only the score model, report-facts file, marking or answer key, and the final report. Do not rely on the first-draft notes.

Check each item:

1. Every table row, total, score rate, and lost mark matches the score model.
2. Every number followed by `分` in `五、阶段目标` belongs to an audited target claim.
3. A full-score section is described as maintaining stability, never as gaining or recovering points.
4. Each diagnosis has a real scoring, response, omission, or reference-answer basis.
5. The report title and final `.docx` file name both contain the student name.
6. `answer-key` reports clearly state the provided answer or rubric as the scoring basis.

Where available, use `$compound-engineering:ce-doc-review` in headless mode on the final Markdown as a supplemental prose and structure review. It does not replace this score calibration and has no authority to alter numeric facts. If any review changes the Markdown, update the report-facts file and run this entire gate again.

## Hard Stops

Stop and correct the draft when the calibration script fails, the independent reading finds a mismatch, or a supplemental review introduces a change that has not been recalibrated. Do not patch the Word file directly to bypass this gate.
