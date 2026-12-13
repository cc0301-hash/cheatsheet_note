# LaTeX 输出

从 skill 根目录运行。逐讲问答和双面 A4 分别沿用原来的 JSON 格式和校验器，无需先生成 Word。Python 需安装 `python-docx`、`lxml`。编译需 XeLaTeX、`xeCJK`、`multicol`、`geometry`、`xcolor` 和 Liberation Serif、Noto Sans CJK SC 字体。Debian 可安装 `texlive-xetex texlive-lang-chinese fonts-liberation fonts-noto-cjk`。

```sh
python scripts/render_latex.py assets/example.json notes.tex
xelatex -no-shell-escape -halt-on-error notes.tex

python scripts/render_latex.py assets/duplex-example.json sheet.tex --columns 2 --scale 0.94
xelatex -no-shell-escape -halt-on-error sheet.tex
```

- 源文件可独立编辑和编译。重新生成会丢失手改内容，默认拒绝覆盖，确认需要重建时用 `--overwrite`。
- 逐讲问答为纵向单栏，题号底色表示优先级。双面 A4 为横向，默认四栏，`--columns` 可选 1–10。双面模式按各面的 `layout` 设定字号和行距，`--scale` 等比调整两者，默认 1。示例用 0.94 给换行留出余量。
- 输入按普通文本转义。公式保留 `runs` 的上下标，Word 原生 OMML 使用已核对的 `plain_text`。复杂分式、矩阵等需要在生成的 .tex 中手工改为数学环境并对照原稿复核。
- 编译后检查日志中缺字、越界提示和 PDF 实际分页。双面版在背面开始前换页，内容过多仍会溢页。逐页核对条目、公式、裁切和可读性，调整栏数、字号或行距后重新编译，保留全部知识点。按用户要求交付 .tex 或 PDF，默认附上两者。

安装 `pypdf` 后可运行 `python -m unittest discover -s scripts`。缺少 XeLaTeX 或 xeCJK 时会跳过 PDF 编译测试。
