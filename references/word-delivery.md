# Word Delivery and Visual QA

## Document Creation

Load the `documents` skill before creating or editing the report. Create a new `.docx` from a clean document rather than editing an unrelated template.

Start Word generation only after the final Markdown and report-facts file pass `calibrate_report.py`. Generate the Word file from that calibrated Markdown without changing substantive wording or numbers.

- Use a title in the form `学生姓名 — 年级学科考试试卷分析报告`.
- Use the same title in the output file name, ending in `.docx`.
- Keep a compact metadata block for exam name, grade, subject, full mark, and verified score.
- Use real Word headings, numbered lists, bullet lists, and tables. Do not fake them with typed symbols.
- Use an installed Chinese font and confirm that the chosen preview renders it correctly.
- Use score tables only for verified numeric results.

## Style

Keep the document practical and easy to scan.

- Use a restrained title, clear heading ladder, readable body text, and one consistent accent color.
- Give tables explicit column widths and allow rows to grow with content.
- Keep headings with their following paragraph where possible.
- Do not use template watermarks, decorative backgrounds, or presentation-style cover pages.
- Do not include explanations of the Skill, its tools, or its internal workflow in the report.

## Visual Quality Gate

1. Render the generated DOCX with the documents workflow.
2. Inspect every rendered page for missing glyphs, clipped text, split or overflowing tables, bad page breaks, overlapping elements, and numbering drift.
3. When LibreOffice rendering shows Chinese glyph loss or renderer-specific defects, inspect the DOCX through macOS Quick Look or another Word-compatible local preview before deciding the document is acceptable.
4. Correct the document and repeat the preview until the report is clean.

Deliver only the final `.docx` unless the user explicitly requests the Markdown source, PDF, or preview images.
