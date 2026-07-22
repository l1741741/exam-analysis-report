# Scoring Policy

## Evidence Hierarchy

Use one scoring basis for the report.

| Basis | Use when | Numeric reporting rule |
|---|---|---|
| `marked` | Item marks, teacher deductions, or a marked total are visible and legible. | Treat marking as authoritative. Reconcile it before reporting. |
| `answer-key` | Marking is absent, but the provided answer key or rubric directly covers the response. | Score against the provided source and state that the report was checked against the reference answer or rubric. |
| `insufficient` | Marking is absent and no usable answer key or rubric exists. | Do not create numeric scores, score rates, lost marks, or numeric targets. Ask for evidence. |

## Reconciliation Rules

1. Build score sections that cover the exam's entire full mark and earned score.
2. Preserve decimal marks when the marking uses them; do not round an earned mark to hide a discrepancy.
3. Treat a supplied total as a cross-check, not as permission to ignore a conflicting item or section sum.
4. If the score table and supplied total disagree, identify the mismatch internally and ask the user to confirm or correct it before publishing a final score.
5. Use one decimal place for score rates. Calculate with the unrounded values first.

## Answer-Key Scoring

Only score against a reference source when it covers the question type.

- Objective questions may use an answer key.
- Short-answer and subjective questions require a rubric, marking points, or another source that makes the judgment reproducible.
- Do not convert a vague model answer into a precise numerical score without a marking rule.
- In the finished report, use a plain sentence such as: `本报告的得分核对以提供的参考答案（或评分标准）为依据。`

## Target Rules

- A section target stays between its current earned mark and its full mark.
- For every numeric target, set `gain_mark` to the exact increase stated in the report and require `target_mark = 当前得分 + gain_mark`.
- The sum of section targets must not exceed the report's total full mark.
- A full-score section is a maintained strength. Suggest review frequency or stability, not additional marks.
- Tie every numeric target to a verified loss point. Avoid catch-all goals such as “每题多拿一分” when the current marks do not support it.

## Insufficient Evidence Response

State plainly what is missing, for example: `答题卡上未见有效评分，且目前没有参考答案或评分标准，暂时无法核定得分。请补充评分依据后再生成正式分析报告。`

Do not call a guess an estimate, an approximate score, or a likely score.
