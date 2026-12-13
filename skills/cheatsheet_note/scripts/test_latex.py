"""Exercise both JSON formats and optionally compile their PDFs."""
import itertools
import json
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

from pypdf import PdfReader

from build_cheatsheet import FORMULA, item_body
from render_latex import escape, formula, prose, render

ASSETS = Path(__file__).resolve().parents[1] / 'assets'


def dense_example():
    """Stress fixture only. Count body text without whitespace or formula IDs."""
    data = json.loads((ASSETS / 'duplex-example.json').read_text(encoding='utf-8'))
    del data['layout']
    items = []
    counts = {}
    for side, target in [('front', 15500), ('back', 19500)]:
        counts[side] = 0
        for item in itertools.cycle(i for i in data['items'] if i['side'] == side):
            items.append(dict(item, id=f'T{len(items):03d}'))
            text = item_body(item)
            for key in data['inline_math']:
                text = text.replace(key, '')
            counts[side] += len(''.join(FORMULA.sub('', text).split()))
            if counts[side] >= target:
                break
    data['items'] = items
    return data, counts


class LatexTests(unittest.TestCase):
    def test_text_and_formulas(self):
        self.assertEqual(escape(r'\input{x} 5% & $a_b#^~'),
                         r'\textbackslash{}input\{x\} 5\% \& \$a\_b\#\textasciicircum{}\textasciitilde{}')
        for legacy in [{'plain_text': 'x_y', 'omml': '<m:oMath/>'}, {'runs': [{'text': '2'}]}]:
            with self.assertRaisesRegex(ValueError, 'latex'):
                formula(legacy)
        self.assertEqual(formula({'latex': r'\sqrt{x_1}'}), r'\(\sqrt{x_1}\)')

    def test_unmarked_equation(self):
        with self.assertRaisesRegex(ValueError, 'inline_math'):
            prose('The mean is m = S / n.')

    def test_examples(self):
        notes = render(ASSETS / 'example.json')
        self.assertIn(r'\heading{【计算】}', notes)
        self.assertIn(r'\indexword{算术平均数}', notes)
        sheet = render(ASSETS / 'duplex-example.json', columns=1)
        self.assertNotIn('[[F:', sheet)
        self.assertIn(r'\(m=\frac{w_1x_1+w_2x_2}{w_1+w_2}\)', sheet)
        self.assertIn(r'\(\frac{16}{4}=4\)', notes)
        self.assertNotIn(r'\begin{multicols}', sheet)
        self.assertEqual(sheet.count(r'\clearpage'), 1)

    @unittest.skipUnless(shutil.which('xelatex') and shutil.which('kpsewhich')
                         and subprocess.run(['kpsewhich', 'xeCJK.sty'], capture_output=True).returncode == 0,
                         'XeLaTeX and xeCJK required')
    def test_compile(self):
        for name, count in [('example', 1), ('duplex-example', 2), ('dense', 2)]:
            with self.subTest(name=name), tempfile.TemporaryDirectory() as tmp:
                path = ASSETS / (name + '.json')
                if name == 'dense':
                    data, counts = dense_example()
                    self.assertGreaterEqual(sum(counts.values()), 35000)
                    path = Path(tmp, 'dense.json')
                    path.write_text(json.dumps(data), encoding='utf-8')
                    source = render(path)
                    self.assertIn(r'\fontsize{6.0000bp}{6.3000bp}', source)
                    self.assertIn(r'\fontsize{4.5000bp}{4.7000bp}', source)
                else:
                    source = render(path, columns=2)
                Path(tmp, 'sample.tex').write_text(source, encoding='utf-8')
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
