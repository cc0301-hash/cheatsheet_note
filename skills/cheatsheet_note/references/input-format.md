# 输入结构

使用 UTF-8 JSON；正文严格按 `items` 次序输出。ID 稳定且唯一，不固定条数。新稿显式填写 `kind` 和 `side`，不要为了使用旧脚本把知识点改成问句。

```json
{
  "title": "考试知识点与公式速查",
  "sections": {"C": "核心概念", "F": "Formula Bank", "E": "Worked Examples"},
  "layout": {
    "front": {"font": 6, "line": 6.3},
    "back": {"font": 4.5, "line": 4.7}
  },
  "logic_terms": ["must", "nonnegative"],
  "core_terms": ["Crossover"],
  "case_terms": [],
  "items": [
    {
      "id": "C1", "kind": "concept", "side": "front", "section": "C",
      "title": "Crossover", "zh": "重组父代已有成分，后代未必更优。",
      "en": [
        "Crossover recombines existing parental components.",
        "An offspring may be better or worse than its parents.",
        "Position-preserving crossover cannot introduce an allele absent at that position."
      ],
      "priority": "core"
    },
    {
      "id": "F1", "kind": "formula", "side": "back", "section": "F",
      "title": "Selection Probability",
      "answer": "[[F:selection]]; [[F:fitness]] is individual fitness. Values must be nonnegative and their total positive."
    },
    {
      "id": "E1", "kind": "example", "side": "back", "section": "E",
      "title": "Normalizing Fitness",
      "answer": "Fitness values 1, 2, 3 give total 6; divide each value by 6 to obtain [[F:values]]. Check that probabilities sum to 1."
    }
  ],
  "formulas": {
    "selection": {"latex": "p_i=\\frac{f_i}{\\sum_j f_j}"},
    "fitness": {"latex": "f_i"},
    "values": {"latex": "\\frac{1}{6},\\frac{1}{3},\\frac{1}{2}"}
  }
}
```

## 条目和布局

- `concept` 必须有 `title`、独立中文 `zh` 和 `en` 数组（2–3 个完整英文句子）。输出为 `ID Title — 中文简释`，换行后英文。程序拒绝明显问句标题，但语义质量、句子是否完整须人工核对。
- `formula`、`example` 使用 `title` 和 `answer`；不添加 `Q:` 或 `A:`。公式项包含公式及符号/条件；例题项保留必要计算过程。
- `side` 为 `front` 或 `back`；先放全部正面，再放全部背面。首次进入背面时强制分页。页数仍由实际渲染决定。
- `layout.front` / `layout.back` 可分别设置 `font`、`line`。字号为正的 0.5 pt 倍数，行距不小于字号。未设置时继承命令行全局值；栏数是全局设置。
- `priority` 为 `core`、`normal`、`case`，只控制编号底色，不等于老师确认的考试概率。
- 可添加 `source`、`origin`、`coverage` 等内部字段；生成器不打印。使用这些映射从原资料核验遗漏，不能只验证生成 JSON 自洽。
- 用户明确要求问答模式时，使用 `kind: "qa"`、`question`、`answer`。旧输入含 `question` 时仍兼容；不得因此将新稿默认转换成问答。

## 公式和来源

- `[[F:key]]` 插入 `formulas` 中的公式。所有已定义公式都必须至少引用一次；未引用或未定义都会失败。**这只能防止已录入公式被漏印，不能证明源文档公式已完整录入。** 另行核对源公式数量、顺序和含义，不固定跨课程数量。
- 新稿只写 `latex`，不加数学定界符。Word 由 Pandoc 自动转换。以下两种字段仅用于兼容旧 Word 数据。
- `runs` 支持真实 `superscript`、`subscript`。`plain_text` 与拼接文字一致，用于核验，不能代替上下标目视检查。
- 复杂公式可使用 `{"omml": "<m:oMath xmlns:m=...>...</m:oMath>", "plain_text": "..."}`；保留原生 Word 数学结构，XML 只取自核对过的公式源。
- 生成器仅支持文本、上下标和 OMML，不支持图片/表格字段。需要复杂公式图像或必要图示时，走 Documents 定制工作流，维护源式、图片和位置映射，不能给脚本塞入未知字段并假定已输出。见生产指引。
- DOCX 提取须检查表格、文本框、跨段说明和原生公式；只读首段或 `Answer:` 后第一段会漏内容。不能静默跳过携带必要知识的对象。

## 命令

从 skill 根目录运行下列命令。使用装有 `python-docx`、`lxml` 和 `pypdf` 的 Python 环境；在 Codex 桌面版中也可使用 workspace dependencies 提供的 Python。

```text
python scripts/build_cheatsheet.py sheet.json --output result.docx --columns 4
python scripts/check_cheatsheet.py sheet.json result.docx --pdf rendered/result.pdf --expected-pages 2
python scripts/restyle_titles.py result.docx
python scripts/test_cheatsheet.py
```

建稿默认拒绝覆盖现有文件；仅当输入包含用户最新编辑，且本轮确实要原位修订时用 `--overwrite`。样式脚本只修改标题样式，仍需重新检查实际分页。
