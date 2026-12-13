#!/usr/bin/env python3
"""Format reviewed Q&A JSON as an editable, compact Word cheatsheet."""
import argparse
import json
import re
from pathlib import Path
from equations import FORMULA, expression, to_omml
from lxml import etree

try:
    from docx import Document
    from docx.oxml import OxmlElement
    from docx.oxml.ns import qn
    from docx.shared import Cm, Pt, RGBColor
except ImportError as exc:
    raise SystemExit("Missing dependency: python-docx. Install it in an authorized environment.") from exc

COLORS = {"high": "FFF2A8", "secondary": "D8E9FF"}
INDEX = "C00000"
SUBANSWER = "17365D"
TAG = re.compile(r"\[\[([^\[\]\r\n]+)\]\]")
LABEL = re.compile(r"【([^【】\[\]\r\n]+)】")
MARKUP = re.compile(r"\[\[([^\[\]\r\n]+)\]\]|【([^【】\[\]\r\n]+)】")
HAN = re.compile(r"[\u3400-\u9fff]")


# High-confidence source-location / lecture narration patterns only.
# These checks intentionally do not reject technical terms such as source signal,
# literature names in eponymous models, real experiment parameters or Lecture titles.
SOURCE_META = re.compile(
    r"\b(?:slides?|ppt|pages?)\s*(?:no\.?\s*)?#?\s*\d+\b"
    r"|\b(?:the|our|this)\s+(?:lecturer|instructor|teacher)\s+(?:said|says|mentioned|explained|emphasized|emphasised|stated|showed|asked|introduced|noted)\b"
    r"|\baccording to (?:the |our |this )?(?:lecture|lecturer|slides?|ppt|transcript|course notes|ta notes)\b"
    r"|\b(?:as shown|as mentioned|as discussed)\s+in\s+(?:the |this )?(?:slides?|ppt|lecture|transcript|course notes)\b"
    r"|\b(?:the|this)\s+(?:slide|ppt|lecture|transcript)\s+(?:shows|showed|states|mentions|illustrates|explains)\b"
    r"|\b(?:in|during)\s+(?:the|this|our)\s+lecture\b"
    r"|(?:PPT|课件|講義|讲义|幻灯片|投影片)\s*第?\s*\d+\s*(?:页|頁|张|張)?"
    r"|(?:录音|錄音|转录|轉錄)\s*\d{1,2}[:：]\d{2}(?:[:：]\d{2})?"
    r"|(?:老师|教師|教师|講師|讲师|课件|課件|录音|錄音|课堂|課堂)(?:中|里|上|曾|明确|反复|特别|所)?(?:提到|指出|讲解|講解|强调|強調|展示|显示|說過|说过|介绍|提出|举例|舉例)"
    r"|(?:根据|根據|依据|依據|参见|參見)(?:老师|教師|课件|課件|录音|錄音|课堂|課堂|PPT|TA笔记)",
    re.IGNORECASE,
)


def reject_source_meta(value, location):
    match = SOURCE_META.search(value)
    if match:
        raise ValueError(
            f"{location} contains source/lecture narration ({match.group(0)!r}); "
            "rewrite as a standalone knowledge point, keeping the technical content."
        )


def single_line(value, location):
    if not isinstance(value, str) or not value.strip() or "\n" in value or "\r" in value:
        raise ValueError(f"{location} must be a non-empty single-line string")
    return value.strip()


def validate(data):
    if not isinstance(data, dict):
        raise ValueError("Root must be an object")
    single_line(data.get("title"), "title")
    sections = data.get("sections")
    if not isinstance(sections, list) or not sections:
        raise ValueError("sections must be a non-empty array")
    referenced = set()
    for i, section in enumerate(sections, 1):
        if not isinstance(section, dict):
            raise ValueError(f"section {i} must be an object")
        heading = single_line(section.get("heading"), f"section {i} heading")
        reject_source_meta(heading, f"section {i} heading")
        items = section.get("items")
        if not isinstance(items, list) or not items:
            raise ValueError(f"section {i} items must be a non-empty array")
        for j, item in enumerate(items, 1):
            loc = f"section {i}, item {j}"
            if not isinstance(item, dict):
                raise ValueError(f"{loc} must be an object")
            if item.get("priority") not in COLORS:
                raise ValueError(f"{loc} priority must be high or secondary")
            question = single_line(item.get("question"), f"{loc} question")
            if not HAN.search(question):
                raise ValueError(f"{loc} question should contain Chinese search terms")
            answer = single_line(item.get("answer"), f"{loc} answer")
            reject_source_meta(question, f"{loc} question")
            reject_source_meta(answer, f"{loc} answer")
            remainder = MARKUP.sub("", answer)
            if any(x in remainder for x in ("[[", "]]", "【", "】")):
                raise ValueError(f"{loc} has malformed or nested keyword/sub-answer markers")
            marks = list(MARKUP.finditer(answer))
            for match in marks:
                ref = FORMULA.fullmatch(match[0])
                if ref:
                    expression(data.get('formulas', {}).get(ref[1], {}))
                    referenced.add(ref[1])
                    continue
                if match[1] is not None and (not HAN.search(match[1]) or "【" in match[1] or "】" in match[1]):
                    raise ValueError(f"{loc} keyword marker must contain Chinese and not contain sub-answer labels")
            labels = [match for match in marks if match[2] is not None]
            if not labels or labels[0].start() != 0:
                raise ValueError(f"{loc} answer must start with a 【sub-answer label】")
            for k, match in enumerate(labels):
                if not match[2].strip():
                    raise ValueError(f"{loc} has an empty sub-answer label")
                stop = labels[k+1].start() if k+1 < len(labels) else len(answer)
                body = answer[match.end():stop].strip()
                if not body or not re.search(r"[\w]", body):
                    raise ValueError(f"{loc} label {match.group(0)} must have answer text")
    if referenced != set(data.get('formulas', {})):
        raise ValueError('Unreferenced formula in lecture notes')
    return data


def create(data, output, size=10.0, east_asian_font="Noto Sans CJK SC", legend=True):
    validate(data)
    if not 6 <= size <= 16:
        raise ValueError("Font size must be between 6 and 16 points")
    doc = Document()
    doc.core_properties.title = data["title"]
    doc.core_properties.author = ""
    doc.core_properties.subject = "Exam revision notes"
    sec = doc.sections[0]
    sec.page_width, sec.page_height = Cm(21), Cm(29.7)
    sec.top_margin = sec.bottom_margin = Cm(1.25)
    sec.left_margin = sec.right_margin = Cm(1.35)
    normal = doc.styles["Normal"]
    normal.font.name = "Arial"
    normal.font.size = Pt(size)
    normal._element.get_or_add_rPr().rFonts.set(qn("w:eastAsia"), east_asian_font)
    normal.paragraph_format.space_before = Pt(0)
    normal.paragraph_format.space_after = Pt(0)
    normal.paragraph_format.line_spacing = 1.0

    def run(p, value, bold=False, color=None, shade=None, font_size=None):
        r = p.add_run(value)
        r.bold = bold
        r.font.name = "Arial"
        r.font.size = Pt(size if font_size is None else font_size)
        r.font.color.rgb = RGBColor.from_string(color or "000000")
        r._r.get_or_add_rPr().rFonts.set(qn("w:eastAsia"), east_asian_font)
        if shade:
            shading = OxmlElement("w:shd")
            shading.set(qn("w:fill"), shade)
            r._r.get_or_add_rPr().append(shading)
        return r

    def para(before=0, after=0, keep_next=False, together=False):
        p = doc.add_paragraph()
        f = p.paragraph_format
        f.space_before, f.space_after = Pt(before), Pt(after)
        f.line_spacing = 1.0
        f.keep_with_next = keep_next
        f.keep_together = together
        return p

    p = para(after=3, keep_next=True)
    run(p, data["title"], bold=True, font_size=max(size + 3, 14))
    if legend:
        p = para(after=4, keep_next=True)
        run(p, "黄色：重点", bold=True, shade=COLORS["high"], font_size=size-1)
        run(p, "   ", font_size=size-1)
        run(p, "蓝色：次重点", bold=True, shade=COLORS["secondary"], font_size=size-1)
        run(p, "   ", font_size=size-1)
        run(p, "红色中文：关键词", bold=True, color=INDEX, font_size=size-1)
        run(p, "   【小问】：答案定位", bold=True, color=SUBANSWER, font_size=size-1)
    number = 0
    for i, section in enumerate(data["sections"], 1):
        p = para(before=4, after=3, keep_next=True)
        run(p, f"{i:02d}  {section['heading']}", bold=True, color="193B5B", font_size=size+1)
        for item in section["items"]:
            number += 1
            p = para(before=.5, after=.5, keep_next=True, together=True)
            question = re.sub(r"^Q\d+[.．、:]\s*", "", item["question"].strip(), flags=re.I)
            run(p, f"Q{number:02d}. {question}", bold=True, shade=COLORS[item["priority"]])
            p = para(after=2, together=True)
            answer = item["answer"].strip()
            last = 0
            for match in MARKUP.finditer(answer):
                if last < match.start():
                    run(p, answer[last:match.start()])
                ref = FORMULA.fullmatch(match[0])
                if ref:
                    xml, _ = to_omml(expression(data['formulas'][ref[1]]))
                    p._p.append(etree.fromstring(xml.encode()))
                elif match[1] is not None:
                    run(p, match[1], bold=True, color=INDEX)
                else:
                    run(p, match.group(0), bold=True, color=SUBANSWER)
                last = match.end()
            if last < len(answer):
                run(p, answer[last:])
    output = Path(output)
    if output.suffix.lower() != ".docx":
        raise ValueError("Output must end in .docx")
    output.parent.mkdir(parents=True, exist_ok=True)
    doc.save(output)
    return number


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--font-size", type=float, default=10)
    parser.add_argument("--east-asian-font", default="Noto Sans CJK SC")
    parser.add_argument("--no-legend", action="store_true")
    args = parser.parse_args()
    try:
        data = json.loads(args.input.read_text(encoding="utf-8-sig"))
        count = create(data, args.output, args.font_size, args.east_asian_font, not args.no_legend)
    except (ValueError, OSError, TypeError) as exc:
        parser.exit(2, f"Error: {exc}\n")
    print(f"Created {args.output} ({count} Q&A items). Content and layout review still required.")


if __name__ == "__main__":
    main()
