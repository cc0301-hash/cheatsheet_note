import shutil
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from zipfile import ZipFile

from lxml import etree

from build_cheatsheet import NS, read_data
from check_cheatsheet import check
from export_cheatsheet import export
from render_latex import render

ASSETS = Path(__file__).resolve().parents[1] / 'assets'


class ExportTests(unittest.TestCase):
    def test_tex_never_calls_pandoc(self):
        with patch('equations.subprocess.run', side_effect=AssertionError):
            for path in ASSETS.glob('*example.json'):
                self.assertIn(r'\frac', render(path))

    @unittest.skipUnless(shutil.which('pandoc'), 'Pandoc required')
    def test_default_word_native_equations(self):
        with tempfile.TemporaryDirectory() as tmp:
            for name in ('example', 'duplex-example'):
                source = ASSETS / (name + '.json')
                prefix = Path(tmp) / name
                docx, = export(source, prefix, columns=2)
                self.assertEqual(docx.suffix, '.docx')
                with ZipFile(docx) as z:
                    root = etree.fromstring(z.read('word/document.xml'))
                self.assertTrue(root.xpath('//m:oMath//m:f', namespaces=NS))
                if name == 'duplex-example':
                    self.assertTrue(root.xpath('//m:rad', namespaces=NS))
                    check(read_data(source), docx)
                with self.assertRaises(FileExistsError):
                    export(source, prefix)
            self.assertEqual(len(list(Path(tmp).iterdir())), 2)
