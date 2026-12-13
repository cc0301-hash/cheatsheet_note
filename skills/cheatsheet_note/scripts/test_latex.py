"""Exercise both JSON formats and optionally compile their PDFs."""
import json
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

from pypdf import PdfReader

from render_latex import escape, formula, render

ASSETS = Path(__file__).resolve().parents[1] / 'assets'


class LatexTests(unittest.TestCase):
    def test_text_and_formulas(self):
        self.assertEqual(escape(r'\input{x} 5% & $a_b#^~'),
                         r'\textbackslash{}input\{x\} 5\% \& \$a\_b\#\textasciicircum{}\textasciitilde{}')
        self.assertEqual(formula({'plain_text': 'x_y', 'omml': '<m:oMath/>'}), r'x\_y')
        self.assertEqual(formula({'runs': [{'text': '2', 'superscript': True}]}),
                         r'\textsuperscript{2}')

    def test_examples(self):
        notes = render(ASSETS / 'example.json')
        self.assertIn(r'\heading{【计算】}', notes)
        self.assertIn(r'\indexword{算术平均数}', notes)
        sheet = render(ASSETS / 'duplex-example.json', columns=1)
        self.assertNotIn('[[F:', sheet)
        self.assertIn(r'\textsubscript{1}', sheet)
        self.assertNotIn(r'\begin{multicols}', sheet)
        self.assertEqual(sheet.count(r'\clearpage'), 1)

    @unittest.skipUnless(shutil.which('xelatex') and shutil.which('kpsewhich')
                         and subprocess.run(['kpsewhich', 'xeCJK.sty'], capture_output=True).returncode == 0,
                         'XeLaTeX and xeCJK required')
    def test_compile(self):
        for name, count in [('example', 1), ('duplex-example', 2)]:
            with self.subTest(name=name), tempfile.TemporaryDirectory() as tmp:
                path = ASSETS / (name + '.json')
                Path(tmp, 'sample.tex').write_text(render(path, 2, 0.94), encoding='utf-8')
                result = subprocess.run(
                    ['xelatex', '-no-shell-escape', '-halt-on-error', '-interaction=nonstopmode', 'sample.tex'],
                    cwd=tmp, capture_output=True, text=True, timeout=60)
                self.assertEqual(result.returncode, 0, result.stdout[-1500:])
                log = Path(tmp, 'sample.log').read_text(encoding='utf-8')
                self.assertNotIn('Missing character:', log)
                self.assertNotIn('Overfull', log)
                pages = PdfReader(Path(tmp, 'sample.pdf')).pages
                self.assertEqual(len(pages), count)
                if count == 2:
                    texts = [''.join(page.extract_text().split()) for page in pages]
                    for item in json.loads(path.read_text(encoding='utf-8'))['items']:
                        self.assertIn(item['id'], texts[int(item['side'] == 'back')])
