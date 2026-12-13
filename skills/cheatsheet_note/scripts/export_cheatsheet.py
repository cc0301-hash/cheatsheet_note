"""Export one reviewed JSON document to Word, XeLaTeX with PDF, or both."""
import argparse
import json
from pathlib import Path
import subprocess
import tempfile

import build_cheatsheet as duplex
import render_cheatsheet as notes
import render_latex


def export(source, prefix, fmt='word', columns=4, overwrite=False):
    extensions = {'word': ('.docx',), 'latex': ('.tex', '.pdf'),
                  'both': ('.docx', '.tex', '.pdf')}[fmt]
    targets = [prefix.parent / (prefix.name + ext) for ext in extensions]
    for target in targets:
        if target.resolve() == source.resolve() or (target.exists() and not overwrite):
            raise FileExistsError(target)
    data = json.loads(source.read_text(encoding='utf-8'))
    lecture = isinstance(data['sections'], list)
    prefix.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=prefix.parent) as tmp:
        base = Path(tmp) / 'result'
        if '.docx' in extensions:
            docx = base.with_suffix('.docx')
            if lecture:
                notes.create(data, docx)
            else:
                duplex.build(duplex.read_data(source), docx, columns=columns)
        if '.tex' in extensions:
            tex = base.with_suffix('.tex')
            tex.write_text(render_latex.render(source, columns), encoding='utf-8')
            result = subprocess.run(
                ['xelatex', '-no-shell-escape', '-halt-on-error', '-interaction=nonstopmode', tex.name],
                cwd=tmp, capture_output=True, text=True, timeout=120)
            if result.returncode:
                raise ValueError(result.stdout[-1500:] + result.stderr)
            log = base.with_suffix('.log').read_text(encoding='utf-8')
            problems = [line for line in log.splitlines() if 'Missing character:' in line or 'Overfull' in line]
            if problems:
                raise ValueError('\n'.join(problems[:5]))
            if not lecture:
                from pypdf import PdfReader
                pages = PdfReader(base.with_suffix('.pdf')).pages
                if len(pages) != 2:
                    raise ValueError(f'Expected two A4 pages, got {len(pages)}. Adjust layout.')
        for target in targets:
            base.with_suffix(target.suffix).replace(target)
    return targets


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('input', type=Path)
    parser.add_argument('prefix', type=Path, help='Output path without extension')
    parser.add_argument('--format', choices=['word', 'latex', 'both'], default='word')
    parser.add_argument('--columns', type=int, choices=range(1, 11), default=4)
    parser.add_argument('--overwrite', action='store_true')
    args = parser.parse_args()
    try:
        for path in export(args.input, args.prefix, args.format, args.columns, args.overwrite):
            print(path)
    except (OSError, ValueError, subprocess.TimeoutExpired) as error:
        parser.exit(2, f'Export failed: {error}\n')
