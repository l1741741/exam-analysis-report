# 试卷分析报告 Skill

`exam-analysis-report` 用于分析一名初中或高中学生的试卷、答题卡及评分依据，并直接输出教师口吻的中文 Word 试卷分析报告。

它面向单个学生，不用于班级成绩统计或批量排名。报告标题和 Word 文件名均包含学生姓名。

## 能力范围

- 覆盖初高中各学科，按试卷内容选择语文写作、理化生实验、数理化过程分、政史地材料与图表等分析模块。
- 有教师评分时严格按评分核分；无评分但有参考答案或评分标准时，可按依据核定得分并在报告中说明。
- 无评分且无可用标准答案时，拒绝输出数值成绩、失分表或数字化提分目标。
- 使用教师口吻撰写固定五段式报告：整体表现、得分分析、各板块分析、下一阶段建议、阶段目标。
- 生成前进行两次校验：先核分，再对最终报告中的表格、目标、姓名、评分依据和诊断证据进行独立校准。
- 生成 `.docx` 后进行渲染预览，检查中文字体、表格、分页、编号和水印等问题。

## 安装

将仓库直接克隆到 Codex 的个人 Skills 目录：

```bash
git clone https://github.com/l1741741/exam-analysis-report.git \
  ~/.codex/skills/exam-analysis-report
```

重新开始一次 Codex 对话后，可使用：

```text
$exam-analysis-report
```

## 使用方式

提供同一名学生的试卷、答题卡，以及可用的评分依据。评分依据可以是教师批改痕迹、题目分数、总分、参考答案或评分标准。

```text
使用 $exam-analysis-report，根据试卷、答题卡和评分依据，为王子妍生成核分准确的 Word 试卷分析报告。
```

Skill 会先确认试卷、答题卡和学生信息能够对应；材料或评分依据不足时，会要求补充，而不是自行估分。

## 质量关卡

1. `check_scores.py` 核验板块分、总分、得分率和目标可得分空间。
2. 以最终 Markdown 成稿为准生成报告事实清单。
3. `calibrate_report.py` 逐项比对最终得分表、阶段目标、姓名命名、评分依据和诊断证据。
4. 将 `$compound-engineering:ce-doc-review` 作为补充的文案与结构审阅；任何修改都必须重新校准。
5. 仅在校准通过后生成 Word 并完成视觉预览。

例如，默写已得满分时，阶段目标只能写“保持稳定”，不能写“默写至少多拿 3 分”。

详细约定见 [references/calibration-gate.md](references/calibration-gate.md)。

## 目录结构

```text
.
├── SKILL.md
├── agents/openai.yaml
├── references/              # 评分、报告结构、二次校准和 Word 交付规则
├── scripts/
│   ├── check_scores.py      # 核分与目标校验
│   └── calibrate_report.py  # 成稿二次校准
└── tests/                   # 回归测试和正反例样本
```

## 验证

核分和二次校准脚本只依赖 Python 标准库：

```bash
python3 -m unittest discover -s tests -p 'test_*.py'
```

## 注意事项

- 不要将学生试卷、答题卡、姓名清单或已生成的个人报告提交到本仓库。
- 文档输出依赖 Codex 的 `documents` Skill；涉及 PDF 时依赖 `pdf` Skill。
- 该 Skill 的目标是提供个人学习诊断，不替代学校正式成绩认定。
