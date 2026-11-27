"""Bounded read-only workbook schema audit; not a numerical benchmark."""
import argparse
import hashlib
import io
import json
import posixpath
import re
from pathlib import Path, PurePosixPath
import xml.etree.ElementTree as ET
import zipfile

SHA256 = 'e1dcef4da16126cdf58c8cd5c7d52e312b43ff65f7e1c571b0bac7982a19f27e'
NS = '{http://schemas.openxmlformats.org/spreadsheetml/2006/main}'
REL = '{http://schemas.openxmlformats.org/officeDocument/2006/relationships}'


def safe_members(z):
    entries = z.infolist()
    names = [e.filename for e in entries]
    if len(names) > 1000 or len(names) != len(set(names)) or sum(e.file_size for e in entries) > 80_000_000:
        raise ValueError('ZIP inventory exceeds limits')
    for e in entries:
        p = PurePosixPath(e.filename)
        if p.is_absolute() or '..' in p.parts or '\\' in e.filename or e.file_size > 20_000_000 or e.flag_bits & 1:
            raise ValueError('unsafe ZIP member')
    return names


def xml(z, name):
    raw = z.read(name)
    if b'<!DOCTYPE' in raw.upper() or b'<!ENTITY' in raw.upper():
        raise ValueError('XML declarations prohibited')
    return ET.fromstring(raw)


def workbook(raw, *, max_rows=8):
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        names = safe_members(z)
        strings = []
        if 'xl/sharedStrings.xml' in names:
            strings = [''.join(t.text or '' for t in e.iter(NS+'t')) for e in xml(z, 'xl/sharedStrings.xml').iter(NS+'si')]
        rels = {e.attrib['Id']: e.attrib['Target'] for e in xml(z, 'xl/_rels/workbook.xml.rels') if e.get('TargetMode') != 'External'}
        out = {}
        for s in xml(z, 'xl/workbook.xml').iter(NS+'sheet'):
            target = rels[s.attrib[REL+'id']]
            name = posixpath.normpath(target.lstrip('/') if target.startswith('/') else posixpath.join('xl', target))
            if not name.startswith('xl/worksheets/') or name not in names:
                raise ValueError('unexpected sheet target')
            root = xml(z, name)
            rows = []
            numeric = formulas = 0
            row_count = 0
            for row in root.iter(NS+'row'):
                cells = []
                for c in row.findall(NS+'c'):
                    addr = c.attrib['r']
                    v = c.find(NS+'v')
                    val = v.text if v is not None else None
                    if c.find(NS+'f') is not None:
                        formulas += 1
                        val = '[formula; cached value not accepted]'
                    elif c.get('t') == 's' and val is not None:
                        val = strings[int(val)]
                    elif c.get('t') == 'inlineStr':
                        val = ''.join(t.text or '' for t in c.iter(NS+'t'))
                    elif val is not None and c.get('t', 'n') == 'n':
                        numeric += 1
                    if val is not None:
                        cells.append([addr, val[:180]])
                if cells:
                    row_count += 1
                    if len(rows) < max_rows:
                        rows.append(cells[:100])
            out[s.attrib['name']] = {'nonempty_rows': row_count, 'numeric_cells': numeric, 'formula_cells': formulas, 'leading_rows': rows}
        return out


def audit(raw, *, expected_sha=SHA256):
    if len(raw) > 10_000_000 or hashlib.sha256(raw).hexdigest() != expected_sha:
        raise ValueError('archive hash or size mismatch')
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        names = safe_members(z)
        selected = [p for p in names if re.fullmatch(r'Data/Figure_[2-6]\.xlsx', p) or re.fullmatch(r'Data/Raw Data/I-V and Power/IV_S\d+/IV_S\d+\.xlsx', p) or p == 'Data/Raw Data/I-V and Power/Sample Description.xlsx']
        if not selected:
            raise ValueError('no expected source workbooks')
        return {'source_sha256': expected_sha, 'status': 'schema inspection only; no normalized output reproduced', 'workbooks': {p: workbook(z.read(p), max_rows=40 if p.endswith('Sample Description.xlsx') else 5) for p in selected}}


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('archive', type=Path)
    args = p.parse_args()
    if args.archive.stat().st_size > 10_000_000:
        raise ValueError('oversize')
    print(json.dumps(audit(args.archive.read_bytes()), ensure_ascii=True))
