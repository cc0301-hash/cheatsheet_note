# Cheatsheet Note

用同一个 Codex skill 把课程资料做成两种可编辑的文档（默认 Word，也支持 LaTeX）。逐讲笔记适合完整复习，双面 A4 适合在限页条件下查概念、公式和例题。

| 成品 | 版式与内容 |
| --- | --- |
| 逐讲问答 | 中文提问，英文作答。深蓝色行内标签标出每个小问的答案，红色中文词便于检索，黄蓝底色区分复习重点。页数随知识量调整。 |
| 双面 A4 | 默认横向两页。正面每个概念配中文简释和 2–3 句英文，背面收录公式、适用条件，以及材料中已有的计算例题。 |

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

## 生成 LaTeX 和 PDF

从源码安装后，可直接说 `$cheatsheet_note 把这讲整理成双面 A4，给我 LaTeX 源码和 PDF。`

两种版式都能复用 Word 版的 JSON，含公式时须补充原生 LaTeX 表达式。参见 [XeLaTeX 安装、示例命令和公式处理](skills/cheatsheet_note/references/latex.md)。

## 单独运行 Word 脚本

将终端切换到 skill 目录，在有 `python-docx`、`lxml`、`pypdf` 的 Python 环境中运行。用下面两条命令可以分别重建逐讲问答和双面 A4 的描述统计示例。

```sh
python scripts/render_cheatsheet.py assets/example.json notes.docx
python scripts/build_cheatsheet.py assets/duplex-example.json --output duplex.docx --font 15 --line 19.5 --columns 2
```

双面 A4 的输入示例和生成命令在 [A4 输入说明](skills/cheatsheet_note/references/input-format.md)。生成后用 Word 或 LibreOffice 检查实际分页、公式和中文字体。

## 许可

本项目采用 [MIT 许可证](LICENSE)。
