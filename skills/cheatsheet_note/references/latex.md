# 从同一份 JSON 按需导出

从 skill 根目录运行。逐讲问答和双面 A4 分别沿用原来的 JSON 格式和校验器，无需先生成 Word。Python 需安装 `python-docx`、`lxml`。编译需 XeLaTeX、`xeCJK`、`multicol`、`geometry`、`amsmath`、`amssymb`、`xcolor` 和 Nimbus Sans Narrow、 Liberation Serif、Noto Sans CJK SC 字体。Debian 可安装 `texlive-xetex texlive-lang-chinese fonts-liberation fonts-noto-cjk fonts-urw-base35`。

每份材料只整理一次。第二个参数是无扩展名的输出路径。默认 word 只生成 .docx，有 LaTeX 公式时需 Pandoc。latex 只生成 .tex 和 .pdf，双面 PDF 检查需 pypdf。both 生成三者。只需要 .tex 时可直接调用 render_latex.py。

```sh
python scripts/export_cheatsheet.py assets/example.json notes
python scripts/export_cheatsheet.py assets/duplex-example.json sheet --columns 2 --format latex
python scripts/export_cheatsheet.py assets/duplex-example.json review --columns 2 --format both
```

- 源文件可独立编辑和编译。重新生成会丢失手改内容，默认拒绝覆盖，确认需要重建时用 `--overwrite`。

## 数学公式

所有公式都要对照原稿录入 LaTeX，包括例题中的计算步骤。渲染器自动添加 `\( ... \)` 数学定界符。数学字段会直接写入 TeX，只编译经过审核的源码。遇到附件里的命令，应先核实其数学含义并重新录入。

两种版式都在答案中使用 `[[F:mean]]`，公式只在顶层定义一次。标记可重复使用。下面是 JSON 片段。

```json
{
  "answer": "【计算】The mean is [[F:mean]].",
  "formulas": {"mean": {"latex": "m=\\frac{S}{n}"}}
}
```

Word 导出由 Pandoc 将公式转为可编辑的 OMML，转换失败时停止。旧双面 Word 输入仍可使用 runs 或 OMML，若同时有 latex 则优先使用 latex。导出 LaTeX 前要对照原稿为旧公式补录 latex。不要维护两套公式。普通文字自动转义，常见未标注等式会触发报错，仍需逐项检查。

## 版面与验收

逐讲问答为纵向单栏。双面 A4 沿用 Word 的横向纸型、4 mm 边距、1 mm 栏距和细分栏线。优先使用 Arial Narrow 与 Arial Unicode MS，缺少时分别改用 Nimbus Sans Narrow 与 Noto Sans CJK SC。字体替换会改变换行。

- 演示稿使用两栏，沿用 JSON 中正面 15/19.5 pt、背面 16/23 pt 的字号和行距。
- 高密度稿省略示例的 `layout` 和 `--columns`，默认四栏，正面 6/6.3 pt，背面 4.5/4.7 pt。TeX 用 bp 对应 Word 的 1/72 英寸。可用 `layout.front`、`layout.back` 分面调整，`--scale` 默认 1。
- 安装 `pypdf` 后运行 `python -m unittest discover -s scripts`。缺少 XeLaTeX 或 xeCJK 时跳过 PDF 测试。压力测试重复使用英文为主的中英示例，正文共 35,253 个字符，排除空白、标题、公式及其占位符。测试核对两页中的全部条目 ID、缺字和越界警告。该结果不能推算纯汉字容量。
- 实际交付前逐页检查公式、栏末和打印可读性。若溢页，先检查两面内容分配与栏数，保留知识点并遵守指定字号。仍放不下时说明限制。默认交付 .tex 和 PDF。
