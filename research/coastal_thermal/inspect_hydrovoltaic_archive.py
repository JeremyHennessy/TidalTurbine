"""Inspect publisher-pinned archive as data only; never execute or extract files."""
import argparse
import hashlib
import io
import json
from pathlib import Path, PurePosixPath
import xml.etree.ElementTree as ET
import zipfile

EXPECTED_MD5 = '9583e304919777fb13ad2dac6a8540a3'
MAX_ARCHIVE = 10_000_000
MAX_TOTAL = 80_000_000
MAX_MEMBER = 20_000_000
NS = '{http://schemas.openxmlformats.org/spreadsheetml/2006/main}'


def validate_zip(z):
    entries = z.infolist()
    names = [x.filename for x in entries]
    if len(entries) > 1000 or len(set(names)) != len(names) or sum(x.file_size for x in entries) > MAX_TOTAL:
        raise ValueError('archive inventory exceeds bounds or duplicate names')
    for x in entries:
        p = PurePosixPath(x.filename)
        if p.is_absolute() or '..' in p.parts or '\\' in x.filename or x.file_size > MAX_MEMBER or x.flag_bits & 1:
            raise ValueError('unsafe or oversized archive member')
    return entries


def workbook_metadata(raw):
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        validate_zip(z)
        xml = ET.fromstring(z.read('xl/workbook.xml'))
        return [x.attrib['name'] for x in xml.iter(NS+'sheet')]


def inspect(raw, *, expected_md5=EXPECTED_MD5):
    if len(raw) > MAX_ARCHIVE or hashlib.md5(raw).hexdigest() != expected_md5:
        raise ValueError('archive size or published checksum mismatch')
    out = {'md5': hashlib.md5(raw).hexdigest(), 'sha256': hashlib.sha256(raw).hexdigest(),
           'bytes': len(raw), 'status': 'source inventory only; no numeric benchmark reproduced'}
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        entries = validate_zip(z)
        files = [x for x in entries if not x.is_dir()]
        out['file_count'] = len(files)
        out['readme_paths'] = [x.filename for x in files if x.filename.lower().endswith('/readme.txt')]
        out['workbooks'] = {x.filename: workbook_metadata(z.read(x)) for x in files
                            if x.filename.lower().endswith('.xlsx') and not PurePosixPath(x.filename).name.startswith('~$')}
        out['iv_workbook_paths'] = [p for p in out['workbooks'] if '/I-V and Power/' in p]
        out['readmes'] = {x.filename: z.read(x).decode('utf-8-sig', errors='replace')[:4000]
                          for x in files if x.filename in out['readme_paths'] and x.file_size <= 4000}
    return out


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('archive', type=Path)
    a = p.parse_args()
    if a.archive.stat().st_size > MAX_ARCHIVE:
        raise ValueError('oversized archive')
    print(json.dumps(inspect(a.archive.read_bytes()), indent=2, ensure_ascii=True))
