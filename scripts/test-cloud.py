"""Render the original fixtures and inspect their DOCX and PDF output."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
from zipfile import ZipFile

from docx import Document
from pypdf import PdfReader

ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / '.agents/skills/cheatsheet_note'
sys.path.insert(0, str(SKILL / 'scripts'))
from build_cheatsheet import build, read_data, FORMULA
from check_cheatsheet import check
from render_cheatsheet import create

OUT = ROOT / 'build'
OUT.mkdir(exist_ok=True)
os.environ.setdefault('XDG_CACHE_HOME', str(ROOT / '.cache'))
office = shutil.which('soffice') or shutil.which('libreoffice')


def verify(name, source, columns=1, data=None):
    word = OUT / (name + '.docx')
    pdf = word.with_suffix('.pdf')
    with tempfile.TemporaryDirectory() as tmp:
        subprocess.run([office, '-env:UserInstallation=' + Path(tmp).as_uri(),
                        '--headless', '--convert-to', 'pdf', '--outdir', tmp, word],
                       check=True, timeout=90)
        shutil.copyfile(Path(tmp) / pdf.name, pdf)
    document = Document(word)
    math = document.element.xpath('//m:oMath')
    assert len(math) == len(FORMULA.findall(source.read_text(encoding='utf8'))) > 0
    assert not document.element.xpath('//w:drawing|//w:pict')
    with ZipFile(word) as archive:
        assert b"[[F:" not in archive.read("word/document.xml")
    fonts = subprocess.check_output(['pdffonts', pdf], text=True)
    assert 'NotoSansCJKsc' in fonts
    pages = PdfReader(pdf).pages
    assert len(pages) == (1 if columns == 1 else 2)
    if columns > 1:
        assert document.element.xpath('//w:cols/@w:num') == [str(columns)]
        if columns >= 4:
            assert min(r.font.size.pt for p in document.paragraphs
                       for r in p.runs if r.font.size) == 5
        check(data, word, pdf)
    print(name, len(math), 'OMML,', len(pages), 'pages', flush=True)


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError("Run without -O")
    notes = SKILL / 'assets/example.json'
    create(json.loads(notes.read_text(encoding='utf8')), OUT / 'notes.docx')
    verify('notes', notes)
    sheet = SKILL / 'assets/duplex-example.json'
    for cols in (2, 4, 5):
        data = read_data(sheet)
        size = 15 if cols == 2 else 5
        if cols != 2:
            data.pop('layout', None)
        name = f'duplex-{cols}'
        build(data, OUT / (name + '.docx'), font=size, columns=cols, overwrite=True)
        verify(name, sheet, cols, data)
        if cols == 2:
            continue
        # Exercise actual column flow without changing the original examples.
        raw = json.loads(sheet.read_text(encoding='utf8'))
        raw.pop('layout')
        raw['items'] = [
            dict(item, id=f"{n}-{item['id']}")
            for side, repeats in [('front', 10), ('back', 6)]
            for n in range(repeats)
            for item in raw['items'] if item.get('side', 'front') == side
        ]
        stress = OUT / f'flow-{cols}.json'
        stress.write_text(json.dumps(raw), encoding='utf8')
        data = read_data(stress)
        name = stress.stem
        build(data, OUT / (name + '.docx'), font=5, columns=cols, overwrite=True)
        verify(name, stress, cols, data)
