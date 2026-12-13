"""Translate reviewed LaTeX expressions to native Word math, only on Word export."""
from functools import lru_cache
from io import BytesIO
import re
import subprocess
from zipfile import ZipFile

from docx.oxml.ns import qn
from lxml import etree

FORMULA = re.compile(r'\[\[F:([\w.-]+)\]\]')


def expression(value):
    source = value.get('latex')
    if not isinstance(source, str) or not source.strip():
        raise ValueError('Missing reviewed latex expression for formula')
    if any(c in source.replace(r'\%', '') for c in '$%\n\r') or r'\(' in source or r'\)' in source:
        raise ValueError('Use a single math expression without delimiters or comments')
    return source.strip()


def verification_text(node):
    """Include symbols stored as OMML structure when checking extracted PDF text."""
    if node.tag == qn('m:t'):
        return node.text or ''
    body = ''.join(verification_text(child) for child in node)
    if node.tag == qn('m:rad'):
        return '√' + body
    if node.tag == qn('m:d'):
        def delimiter(key, default):
            char = node.find(qn('m:dPr') + '/' + qn(key))
            return default if char is None else char.get(qn('m:val'), default)
        return delimiter('m:begChr', '(') + body + delimiter('m:endChr', ')')
    return body


@lru_cache(maxsize=512)
def to_omml(source):
    try:
        result = subprocess.run(
            ['pandoc', '-f', 'markdown', '-t', 'docx', '--fail-if-warnings'],
            input=f'${source}$'.encode(), capture_output=True, timeout=30)
    except FileNotFoundError as error:
        raise ValueError('Install Pandoc to export LaTeX equations to Word') from error
    if result.returncode:
        raise ValueError(f'Cannot convert {source!r}: {result.stderr.decode(errors="replace")}')
    with ZipFile(BytesIO(result.stdout)) as archive:
        root = etree.fromstring(archive.read('word/document.xml'))
    nodes = list(root.iter(qn('m:oMath')))
    if len(nodes) != 1 or list(root.iter(qn('w:t'))):
        raise ValueError(f'Expected one native Word equation for {source!r}')
    return etree.tostring(nodes[0], encoding='unicode'), verification_text(nodes[0])


def word_formula(value):
    if 'latex' not in value:
        return value  # Legacy Word-only runs or reviewed OMML.
    xml, text = to_omml(expression(value))
    return {'omml': xml, 'plain_text': text}
