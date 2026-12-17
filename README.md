# Cheatsheet Note

用同一个 Codex skill 把课程资料做成两种可编辑的文档（默认 Word，也支持 LaTeX）。逐讲笔记适合完整复习，双面 A4 适合在限页条件下查概念、公式和例题。

| 成品 | 版式与内容 |
| --- | --- |
| 逐讲问答 | 中文提问，英文作答。深蓝色行内标签标出每个小问的答案，红色中文词便于检索，黄蓝底色区分复习重点。页数随知识量调整。 |
| 双面 A4 | 默认横向两页。正面每个概念配中文简释和 2–3 句英文，背面收录公式、适用条件，以及材料中已有的计算例题。 |

## 网页版 Codex 云端使用

选择本仓库和包含本配置的分支，在环境的安装脚本中填入 `bash scripts/setup-cloud.sh`。首次安装需要联网。项目技能 [.agents/skills/cheatsheet_note](.agents/skills/cheatsheet_note) 通过相对符号链接复用原目录，保留 Git 的符号链接即可，无须个人安装。若技能列表未刷新，新建任务或直接要求读取 `skills/cheatsheet_note/SKILL.md`。

在仓库根目录运行以下命令可复测。新任务若有 .venv，也要先激活它。

```bash
bash scripts/setup-cloud.sh
if [ -x .venv/bin/python ]; then source .venv/bin/activate; fi
python3 -m unittest discover -s skills/cheatsheet_note/scripts
python3 scripts/test-cloud.py
```

脚本优先复用已满足 requirements.txt 的环境，否则使用项目虚拟环境。Debian/Ubuntu 缺少系统组件时需 root 或 sudo 安装 Python 3 和 venv、Pandoc、LibreOffice Writer/Math、Fontconfig、Noto CJK、Liberation、DejaVu 和 Poppler。无 sudo 时选用预装这些组件的镜像。可用 `soffice` 调用 LibreOffice。可选 LaTeX 编译另需 XeLaTeX 和 xeCJK，详见 [LaTeX 说明](skills/cheatsheet_note/references/latex.md)。

上传课件后，可以直接发送以下请求。

> $cheatsheet_note 请按讲次整理附件，制作中文提问、英文回答的 Word 讲义，再生成横向双面 A4 四栏速查表。正文最小 5 pt，公式用 OMML。用 LibreOffice 导出 PDF，确认恰好两页、无裁切，交付两份 DOCX 和对应 PDF。

[示例成品](examples/cloud) 在本次测试环境中由原始 JSON 生成。复测会重写 build/ 下的同名测试文件。notes 为单页讲义，duplex-2 保留原例正反面 15 和 16 pt。duplex-4 和 duplex-5 仅在内存中移除优先级更高的 layout，使用 5 pt 正文。原例较短，另用 flow-4 和 flow-5 重复条目测试跨栏，仅用于排版验证。5 pt 适用于速查表，讲义正文仍为 6–16 pt。

自制速查表时，按[输入说明](skills/cheatsheet_note/references/input-format.md)整理 JSON。需要统一字号时去掉 layout 或同步修改两面设置。用 `build_cheatsheet.py` 的 `--columns 5 --font 5` 指定五栏。含公式段落使用最小行距，允许分数和根式撑高行。用 latex 字段生成可编辑公式，旧版 runs 仅保留文本格式。不同机器可能换字体或重新分页，打印前逐页查看 PDF，横向双面通常选短边翻转。

## 安装

1. 下载 [cheatsheet_note.zip](https://github.com/rwang181-oss/cheatsheet_note/releases/latest/download/cheatsheet_note.zip) 并解压。
2. 将解压出的 `cheatsheet_note` 文件夹放进 Codex 个人技能目录，默认是 `~/.codex/skills/`。安装后的入口是 `~/.codex/skills/cheatsheet_note/SKILL.md`。从源码安装时，复制 [skills/cheatsheet_note](skills/cheatsheet_note) 即可。
3. 在新的 Codex 对话中输入 `$cheatsheet_note`，附上课程资料或现有的 Word 笔记。

## 调用示例

```text
$cheatsheet_note 把这讲的课件和录音稿整理成中英问答，每个小问都加上定位标签。
```

```text
$cheatsheet_note 把这些复习笔记压成一张双面 A4，保留完整公式和有计算步骤的例题。
```

可以先打开[逐讲笔记示例](skills/cheatsheet_note/assets/lecture-notes.docx)或[双面 A4 示例](skills/cheatsheet_note/assets/reference.docx)查看成品。两个示例均使用通用教学素材。

## 按需导出 Word 或 LaTeX

从源码安装后，在 skill 目录运行。公式只写一次，使用 LaTeX 语法。Word 端通过 Pandoc 生成可编辑公式，LaTeX 端直接使用源码并用 XeLaTeX 编译。参见[依赖和公式示例](skills/cheatsheet_note/references/latex.md)。

```sh
python scripts/export_cheatsheet.py assets/example.json notes
python scripts/export_cheatsheet.py assets/duplex-example.json sheet --columns 2 --format latex
python scripts/export_cheatsheet.py assets/duplex-example.json review --columns 2 --format both
```

## 单独运行 Word 脚本

安装 Pandoc 后，将终端切换到 skill 目录，在有 `python-docx`、`lxml`、`pypdf` 的 Python 环境中运行。用下面两条命令可以分别重建逐讲问答和双面 A4 的描述统计示例。

```sh
python scripts/render_cheatsheet.py assets/example.json notes.docx
python scripts/build_cheatsheet.py assets/duplex-example.json --output duplex.docx --font 15 --line 19.5 --columns 2
```

双面 A4 的输入示例和生成命令在 [A4 输入说明](skills/cheatsheet_note/references/input-format.md)。生成后用 Word 或 LibreOffice 检查实际分页、公式和中文字体。

## 许可

本项目采用 [MIT 许可证](LICENSE)。
