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


def prose(text):
    if re.search(r'[=√∑∫×÷±≤≥≈−]|\d\s*/\s*\d', text):
        raise ValueError(f'Check unmarked math and add inline_math for {text!r}')
    return escape(text)


def marked(text, pattern, render):
    parts = []
    start = 0
    for match in pattern.finditer(text):
        parts.extend((prose(text[start:match.start()]), render(match)))
        start = match.end()
    return ''.join(parts) + prose(text[start:])


def lecture(data):
    pattern = re.compile('|'.join([notes.MARKUP.pattern, *inline_pattern(data)]))

    def label(match):
        if not match.lastindex:
            return formula({'latex': data['inline_math'][match[0]]})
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
            yield marked(item['answer'], pattern, label) + r'\par\smallskip'


def formula(value):
    source = value.get('latex')
    if not isinstance(source, str) or not source.strip():
        raise ValueError('Missing reviewed latex expression for formula')
    if any(c in source.replace(r'\%', '') for c in '$%\n\r') or r'\(' in source or r'\)' in source:
        raise ValueError('Use a single math expression without delimiters or comments')
    return rf'\({source}\)'


def inline_pattern(data):
    expressions = data.get('inline_math', {})
    if '' in expressions:
        raise ValueError('Empty inline_math key')
    return [re.escape(key) for key in sorted(expressions, key=len, reverse=True)]


def sheet(data, columns, scale):
    colors = {}
    for key, color in [('core_terms', 'FFF0A8'), ('case_terms', 'E0F2DD'), ('logic_terms', 'FFDCDD')]:
        colors.update({term: color for term in data.get(key, []) if term})
    terms = [re.escape(t) for t in sorted(colors, key=len, reverse=True)]
    pattern = re.compile('|'.join([duplex.FORMULA.pattern, *inline_pattern(data), *terms, r'\d+\s*/\s*\d+', r'\d+(?:[,.]\d+)*%?']))

    def highlight(match):
        if match[1]:
            return formula(data['formulas'][match[1]])
        if match[0] in data.get('inline_math', {}):
            return formula({'latex': data['inline_math'][match[0]]})
        if '/' in match[0] and match[0] not in colors:
            return prose(match[0])
        color = colors.get(match[0], 'DAECFF')
        return rf'\highlight{{{color}}}{{{escape(match[0])}}}'

    for side in ('front', 'back'):
        items = [item for item in data['items'] if item.get('side', 'front') == side]
        if not items:
            continue
        if side == 'back':
            yield r'\clearpage'
        layout = data.get('layout', {}).get(side, {})
        size = float(layout.get('font', 6 if side == 'front' else 4.5))
        line = float(layout.get('line', size + (0.3 if side == 'front' else 0.2)))
        if not (0 < size <= line and math.isfinite(line)):
            raise ValueError('Expected finite line >= font > 0')
        yield rf'\fontsize{{{size * scale:.4f}bp}}{{{line * scale:.4f}bp}}\selectfont'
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
        latin = r'\setmainfont{Liberation Serif}'
        body = lecture(notes.validate(data))
    else:
        geometry = 'landscape,margin=4mm'
        latin = r'\IfFontExistsTF{Arial Narrow}{\setmainfont{Arial Narrow}}{\setmainfont{Nimbus Sans Narrow}}'
        body = sheet(duplex.read_data(path, check_formula=formula), columns, scale)
    return '\n'.join([
        r'\RequirePackage{fix-cm}', r'\documentclass[a4paper]{article}',
        rf'\usepackage[{geometry}]{{geometry}}',
        r'\usepackage{xeCJK,xcolor,multicol,amsmath,amssymb}', latin,
        r'''\IfFontExistsTF{Arial Unicode MS}{\setCJKmainfont{Arial Unicode MS}}{\setCJKmainfont{Noto Sans CJK SC}}
\pagestyle{empty}
\widowpenalty=10000
\clubpenalty=10000
\setlength{\parindent}{0pt}
\setlength{\columnsep}{1mm}
\setlength{\columnseprule}{0.2pt}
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
