# Score Model

Use this normalized JSON shape before producing a numeric report.

```json
{
  "scoring_basis": "marked",
  "total_full_mark": 150,
  "reported_total": 104,
  "sections": [
    {
      "name": "客观选择题",
      "full_mark": 39,
      "earned_mark": 33
    },
    {
      "name": "默写",
      "full_mark": 8,
      "earned_mark": 8
    }
  ],
  "targets": [
    {
      "name": "客观选择题",
      "target_mark": 36,
      "gain_mark": 3
    },
    {
      "name": "默写",
      "target_mark": 8,
      "gain_mark": 0
    }
  ]
}
```

## Fields

- `scoring_basis`: `marked`, `answer-key`, or `insufficient`.
- `total_full_mark`: Full mark for the complete exam.
- `reported_total`: Optional score reported by the user or visible on the answer card. Omit only when the model is scored from a provided answer key or rubric and no total is supplied.
- `sections`: Every reported score section. Each section needs a unique `name`, `full_mark`, and `earned_mark`.
- `targets`: Optional numeric future targets. Each target name must match one score section. `target_mark` is the intended score and `gain_mark` is the exact increase that may appear in report prose; the checker requires `target_mark = 当前得分 + gain_mark`.

Do not add a target for a purely qualitative recommendation. When a full-score section needs a maintenance goal, record `gain_mark: 0` and write `保持` or `稳定` in the report, never `再多拿分`.

## Audit Result

The checker prints JSON with:

- `valid`: `true` only when all values and reconciliations are valid.
- `numeric_report_allowed`: `true` only for a valid `marked` or `answer-key` model.
- `computed_total`: Sum of section earned marks.
- `computed_full_mark`: Sum of section full marks.
- `section_rates`: One-decimal score rates by section.
- `errors`: Blocking reasons that must be resolved before numeric reporting.
- `warnings`: Non-blocking notes for the report author.

For `insufficient`, use an empty `sections` list and omit `reported_total`. The checker returns `numeric_report_allowed: false` even when the JSON is structurally valid.
