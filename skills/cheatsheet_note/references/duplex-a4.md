# 一张双面 A4 考试速查表

## 正反面的内容

- 正面是概念页，每条用概念名作标题，紧接一句中文简释，另起一行写 2–3 句完整英文，说明定义、机制、区别、限制或应用。来源中的问句可以转成概念标题。若已给出符合要求的英文，保留原句。
- 背面是完整的 Formula Bank 及来源中已有的关键计算例题。独立公式以及用于例题的公式都要保留；写出符号、单位、适用条件和必要步骤，例题保留数值、过程、结果与易错点。按用户明确要求才另编练习。
- 明确要求双面问答，或维护已有双面问答稿时，使用生成器兼容的 `qa` 条目。普通逐讲复习笔记使用逐讲渲染器。
- 收紧版面时先固定已审核内容。只在授权范围内精简，保留英文解释、公式及必要计算步骤。若版面与内容要求仍冲突，说明具体放不下的内容。源笔记的原版、当前成品及输入分别核对，避免覆盖用户新增的修改。

## 排版和验证

默认横向 297 × 210 mm，一张纸双面恰好两页。内容标题常规字重深红 `B00020`，章节标题常规字重深蓝 `1F4E79`，正文黑色，英文 Arial Narrow，中文 Noto Sans CJK SC。四色高亮依次为概念黄 `FFF0A8`、数值和公式蓝 `DAECFF`、条件和逻辑粉 `FFDCDD`、案例绿 `E0F2DD`。

1. 查阅[模板清单](../artifact-template.json)、[参考 Word](../assets/reference.docx) 和[预览](../assets/preview.png)。范本展示正面的中英概念和背面的公式、计算例题，可用来对照配色、栏宽和双面内容。依实际材料建立稳定条目 ID、来源映射，记录原始来源哈希，读取图表、文本框及跨段公式与说明。
2. 按[A4 输入规范](input-format.md)撰写 JSON，从 skill 根目录运行 [build_cheatsheet.py](../scripts/build_cheatsheet.py)。正面条目在前，背面起始处分页。渲染后才可确认正面能否装下一页。
3. 默认 4 mm 边距、1 mm 栏距、细竖分栏线，无页眉、页脚或页码。可以 4 栏、正面 6 pt／6.3 pt 行距和背面 4.5 pt／4.7 pt 行距起排。先减少多余空行和段距，再按实际空余空间试用较大字号、调整栏数。按用户指定页数修订现成文件时，按该文件目标验收。
4. 依据[排版与核验](production.md)从原资料核对到审阅输入，再到 Word。运行 [check_cheatsheet.py](../scripts/check_cheatsheet.py) 检查顺序、双语文字、公式和样式，结合渲染 PDF 核对实际页数和正反面内容。逐页放大复查公式和栏末，特别检查重叠与裁切。能使用原生 Word 时复核其分页。结果有分歧时先解决再交付。
5. 纯标题样式调整可用 [restyle_titles.py](../scripts/restyle_titles.py)，复核文字和分页。复杂公式优先采用 Word 数学对象，必要时依生产指引使用高分辨率图片，保留公式源并向用户说明编辑方式。交付可按需要说明实际字号、页数及双面打印设置（实际大小、横向、短边翻转）。

```sh
python scripts/build_cheatsheet.py sheet.json --output result.docx --columns 4
python scripts/check_cheatsheet.py sheet.json result.docx --pdf rendered/result.pdf --expected-pages 2
```
