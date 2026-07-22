---
name: exam-analysis-report
description: Analyze one middle- or high-school student's exam paper and answer card for any subject, reconcile scores from marked work or an answer key, and create a teacher-voiced Chinese Word report named for the student. Use when users provide exam PDFs/images, answer cards, scores, marking, rubrics, or ask for an individual exam analysis and DOCX report.
---

# Individual Exam Analysis Report

Create one accurate, personalized Word report for one middle- or high-school student. Keep the report structure stable across subjects while selecting only the subject modules supported by the exam.

## Scope

- Analyze one student's materials per run. Do not combine students or produce class-level analysis.
- Accept exam papers, answer cards, answer keys, rubrics, and marking as PDFs or images.
- Produce a `.docx` by default. Include the student's name in both the report title and file name.
- Use simplified Chinese and a natural teacher voice. Do not mention AI, OCR, image recognition, or internal analysis procedures in the report.

## Workflow

### 1. Inventory and Classify Materials

Identify the student name, grade, subject, exam name, full mark, original paper, answer card, and every item of score evidence before drafting.

- For PDFs, load the `pdf` skill before extracting or rendering pages.
- View answer-card images or rendered PDF pages directly when handwriting, marking, and layout matter.
- For Word creation and visual QA, load the `documents` skill.
- If the student name, full mark, or material pairing is unclear, ask for clarification before creating a report.

### 2. Establish the Scoring Basis

Read [scoring-policy.md](references/scoring-policy.md) before assigning any score.

Classify the run as exactly one of:

- `marked`: visible teacher marks, item scores, or a reliable marked total.
- `answer-key`: no usable marking, but a relevant answer key or rubric supports scoring.
- `insufficient`: neither marking nor a usable answer key/rubric is available.

For `insufficient`, do not estimate a numeric score, score table, lost marks, or numerical stage goals. Ask for scoring evidence. Only proceed with a non-numeric qualitative review when the user explicitly asks for that narrower result.

### 3. Normalize and Audit Scores

Build a score model that covers the whole reported exam. Read [score-model.md](references/score-model.md), then run:

```bash
python3 scripts/check_scores.py --input /path/to/score-model.json
```

Resolve every error before writing the report. In particular:

- Section scores must add up to the reported score when a reported score exists.
- Earned marks must stay within each section's full mark.
- Score rates use `earned / full * 100` and are rounded to one decimal place.
- A target must not exceed the section's full mark or promise additional marks from an already full-score section.
- For every numeric stage goal, enter both `target_mark` and `gain_mark`; use only the audited `gain_mark` in phrases such as `多拿 X 分`. A full-score section has `gain_mark: 0` and may only be described as a maintained strength.

When scoring comes from an answer key or rubric rather than visible marking, include one natural sentence in the report's score-analysis introduction stating that the score was checked against the provided reference answer or rubric. Do not describe it as an estimate.

### 4. Draft the Report

Read [report-structure.md](references/report-structure.md). Keep the five top-level sections in every report:

1. Overall performance
2. Score analysis
3. Section analysis
4. Next-stage study guidance
5. Stage goals

Use subject modules only when the paper contains the relevant tasks and the student's work provides evidence. Tie every diagnosis to an actual response, marking pattern, omission, or repeated error. Describe full-score sections as strengths to maintain, never as places to gain more points.

### 5. Calibrate the Finished Report

Read [calibration-gate.md](references/calibration-gate.md). Before generating Word:

- Save the finished report as Markdown and create its report-facts JSON from the final text, not from draft notes.
- Run `scripts/calibrate_report.py` with the passing score model, report-facts JSON, and final Markdown.
- Perform the independent second reading in the calibration gate. Use `$compound-engineering:ce-doc-review` in headless mode as a supplemental prose and structure review when available.
- Treat any calibration failure as blocking. If any review changes the Markdown, refresh the report-facts JSON and rerun the score and report calibration before proceeding.

### 6. Generate and Verify the Word File

Read [word-delivery.md](references/word-delivery.md). Generate a new `.docx` rather than editing an unrelated template. Use real headings, lists, and tables.

Run the document render-and-preview loop before delivery. Fix missing Chinese glyphs, watermarks, clipped content, split tables, incorrect numbering, or spacing defects, then preview again. Deliver only the final Word file unless the user asks for other formats.

## Hard Stops

Stop and ask for clarification instead of guessing when:

- The answer card cannot be matched to the paper or student.
- The reported total conflicts with verified section scores.
- A score is requested but the run is `insufficient`.
- A requested stage target contradicts the verified score model.
- The final report, report-facts file, or supplemental review has not passed the calibration gate.
- A Word preview shows an unresolved rendering or layout defect.

## Resources

- [scoring-policy.md](references/scoring-policy.md): Evidence hierarchy, reconciliation rules, and reporting limits.
- [score-model.md](references/score-model.md): Input shape for deterministic score and target checks.
- [report-structure.md](references/report-structure.md): Stable report framework, modules, and teacher-voice rules.
- [word-delivery.md](references/word-delivery.md): DOCX creation, naming, and visual QA requirements.
- [calibration-gate.md](references/calibration-gate.md): Mandatory post-draft score, target, evidence, and naming calibration.
- `scripts/check_scores.py`: Deterministic score-model audit.
- `scripts/calibrate_report.py`: Deterministic audit of the final report against the score model.
