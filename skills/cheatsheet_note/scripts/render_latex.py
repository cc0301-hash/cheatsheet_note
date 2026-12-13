"""Render either reviewed cheatsheet JSON format as standalone XeLaTeX."""
import argparse
import json
import math
import re
from pathlib import Path

import build_cheatsheet as duplex
import render_cheatsheet as notes


ESCAPES = str.maketrans({
    **{c: '\\' + c for c in '#$%&_{}'},
    '\\': r'\textbackslash{}', '^': r'\textasciicircum{}',
    '~': r'\textasciitilde{}', '\n': r'\newline{}',
})


def escape(text):
    return text.translate(ESCAPES)


def marked(text, pattern, render):
    parts = []
    start = 0
    for match in pattern.finditer(text):
        parts.extend((escape(text[start:match.start()]), render(match)))
        start = match.end()
    return ''.join(parts) + escape(text[start:])


def lecture(data):
    def label(match):
        if match[1]:
            return rf'\indexword{{{escape(match[1])}}}'
        return rf'\heading{{{escape(match[0])}}}'

    number = 0
    for i, section in enumerate(data['sections'], 1):
        yield rf'\medskip\heading{{{i:02d}  {escape(section["heading"])}}}\par\nobreak'
        for item in section['items']:
            number += 1
            question = re.sub(r'^Q\d+[.．、:]\s*', '', item['question'].strip(), flags=re.I)
            color = notes.COLORS[item['priority']]
            yield rf'\highlight{{{color}}}{{Q{number:02d}.}} \textbf{{{escape(question)}}}\par\nobreak'
            yield marked(item['answer'], notes.MARKUP, label) + r'\par\smallskip'


def formula(value):
    if 'runs' not in value:
        return escape(value['plain_text'])
    parts = []
    for run in value['runs']:
        text = escape(run['text'])
        if run.get('superscript'):
            text = rf'\textsuperscript{{{text}}}'
        elif run.get('subscript'):
            text = rf'\textsubscript{{{text}}}'
        parts.append(text)
    return ''.join(parts)


def sheet(data, columns, scale):
    colors = {}
    for key, color in [('core_terms', 'FFF0A8'), ('case_terms', 'E0F2DD'), ('logic_terms', 'FFDCDD')]:
        colors.update({term: color for term in data.get(key, []) if term})
    terms = [re.escape(t) for t in sorted(colors, key=len, reverse=True)]
    pattern = re.compile('|'.join([duplex.FORMULA.pattern, *terms, r'\d+(?:[,.]\d+)*%?']))

    def highlight(match):
        if match[1]:
            return formula(data['formulas'][match[1]])
        color = colors.get(match[0], 'DAECFF')
        return rf'\highlight{{{color}}}{{{escape(match[0])}}}'

    for side in ('front', 'back'):
        items = [item for item in data['items'] if item.get('side', 'front') == side]
        if not items:
            continue
        if side == 'back':
            yield r'\clearpage'
        layout = data.get('layout', {}).get(side, {})
        size = float(layout.get('font', 6))
        line = float(layout.get('line', size * 1.18))
        if not (0 < size <= line and math.isfinite(line)):
            raise ValueError('Expected finite line >= font > 0')
        yield rf'\fontsize{{{size * scale:.4f}pt}}{{{line * scale:.4f}pt}}\selectfont'
        if columns > 1:
            yield rf'\begin{{multicols}}{{{columns}}}'
        previous = None
        for item in items:
            section = item['section']
            if section != previous:
                yield rf'\heading{{{escape(data["sections"][section])}}}\par\nobreak'
                previous = section
            color = duplex.COLORS[item.get('priority', 'normal')]
            yield (rf'\highlight{{{color}}}{{{escape(item["id"])}}} '
                   rf'\indexword{{{escape(duplex.item_title(item))}}}'
                   + escape(duplex.item_separator(item))
                   + marked(duplex.item_body(item), pattern, highlight) + r'\par')
        if columns > 1:
            yield r'\end{multicols}'


def render(path, columns=4, scale=1.0):
    data = json.loads(Path(path).read_text(encoding='utf-8'))
    if isinstance(data['sections'], list):
        geometry = 'margin=15mm'
        body = lecture(notes.validate(data))
    else:
        geometry = 'landscape,margin=5mm'
        body = sheet(duplex.read_data(path), columns, scale)
    return '\n'.join([
        r'\documentclass[a4paper]{article}',
        rf'\usepackage[{geometry}]{{geometry}}',
        r'''\usepackage{xeCJK,xcolor,multicol}
\setmainfont{Liberation Serif}
\setCJKmainfont{Noto Sans CJK SC}
\pagestyle{empty}
\widowpenalty=10000
\clubpenalty=10000
\setlength{\parindent}{0pt}
\setlength{\columnsep}{4mm}
\setlength{\multicolsep}{2pt}
\setlength{\fboxsep}{0.5pt}
\newcommand{\heading}[1]{\textcolor[HTML]{17365D}{\textbf{#1}}}
\newcommand{\indexword}[1]{\textcolor[HTML]{B00020}{\textbf{#1}}}
\newcommand{\highlight}[2]{\colorbox[HTML]{#1}{#2}}
\begin{document}
\setlength{\emergencystretch}{2em}''',
        rf'{{\large\heading{{{escape(data["title"])}}}}}\par\nobreak',
        *body, r'\end{document}', '',
    ])


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('input', type=Path)
    parser.add_argument('output', type=Path)
    parser.add_argument('--columns', type=int, choices=range(1, 11), default=4)
    parser.add_argument('--scale', type=float, default=1.0, help='Scale duplex font and line spacing')
    parser.add_argument('--overwrite', action='store_true')
    args = parser.parse_args()
    if args.output.suffix != '.tex' or args.input.resolve() == args.output.resolve():
        parser.error('Choose a separate .tex output file')
    if not 0.1 <= args.scale <= 10:
        parser.error('Scale must be between 0.1 and 10')
    source = render(args.input, args.columns, args.scale)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open('w' if args.overwrite else 'x', encoding='utf-8') as out:
        out.write(source)
