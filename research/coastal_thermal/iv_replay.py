"""Pinned source replay of signed V*I; physical current convention remains explicit."""
import argparse
import hashlib
import io
import json
import math
import posixpath
import re
import statistics
from pathlib import Path
import zipfile
from research.coastal_thermal.iv_schema import SHA256, NS, REL, safe_members, xml

CONCENTRATIONS = ['1uM KCl', '10uM KCl', '100uM KCl', '1 mM KCl', '10 mM KCl', '100 mM KCl', '1 M KCl']
SAMPLES = (1,4,5,6,7,8,9,10,11,12)


def column(n):
    if n < 1:
        raise ValueError('invalid column')
    s = ''
    while n:
        n, rem = divmod(n-1, 26)
        s = chr(65+rem)+s
    return s


def colnum(s):
    n = 0
    for c in s:
        n = 26*n+ord(c)-64
    return n


def sheet(raw, sheet_name):
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        names = safe_members(z)
        strings = []
        if 'xl/sharedStrings.xml' in names:
            strings = [''.join(t.text or '' for t in e.iter(NS+'t')) for e in xml(z, 'xl/sharedStrings.xml').iter(NS+'si')]
        rels = {e.attrib['Id']: e.attrib['Target'] for e in xml(z, 'xl/_rels/workbook.xml.rels') if e.get('TargetMode') != 'External'}
        matched = [e for e in xml(z, 'xl/workbook.xml').iter(NS+'sheet') if e.get('name') == sheet_name]
        if len(matched) != 1:
            raise ValueError('sheet name not unique')
        target = rels[matched[0].attrib[REL+'id']]
        name = posixpath.normpath(target.lstrip('/') if target.startswith('/') else posixpath.join('xl', target))
        if not name.startswith('xl/worksheets/') or name not in names:
            raise ValueError('invalid target')
        cells = {}
        for c in xml(z, name).iter(NS+'c'):
            a = c.attrib['r']; f = c.find(NS+'f'); v = c.find(NS+'v')
            if a in cells:
                raise ValueError('duplicate cell')
            val = v.text if v is not None else None
            if f is not None:
                cells[a] = {'formula':f.text or '', 'attributes':dict(f.attrib), 'cache':val}
            elif c.get('t') == 's' and val is not None:
                cells[a] = strings[int(val)]
            elif c.get('t') == 'inlineStr':
                cells[a] = ''.join(t.text or '' for t in c.iter(NS+'t'))
            elif val is not None and c.get('t','n') == 'n':
                x = float(val)
                if not math.isfinite(x):
                    raise ValueError('nonfinite number')
                cells[a] = x
    return cells


def curve(points):
    if len(points)<2 or not all(math.isfinite(v) and math.isfinite(i) for v,i in points):
        raise ValueError('invalid curve')
    products = [(v*i,v,i) for v,i in points]
    positive = max(products, key=lambda p:p[0]); negative = min(products,key=lambda p:p[0])
    return {'n':len(points), 'max_vi':positive[0], 'max_vi_v':positive[1], 'max_vi_i':positive[2],
            'min_vi':negative[0], 'min_vi_v':negative[1], 'min_vi_i':negative[2]}


def blocks(cells, sample):
    names = CONCENTRATIONS
    vcols = ['B','J','R','Z','AH','AP','AX']; labelrow=2; start=3
    if sample == 4:
        vcols=['A','I','Q','Y','AG','AO','AW','BE']; names=['DI water']+names
    if sample == 7:
        vcols=['B','H','N','S','Y','AE','AK']; labelrow=1; start=2
    out=[]
    for vc,label in zip(vcols,names):
        n=colnum(vc); current_cols=[column(n+j) for j in (1,2,3)]
        # Concentration heading can be displaced by one column in merged cells.
        candidates=[cells.get(column(n+j)+str(labelrow)) for j in (1,2,3)]
        if label not in candidates:
            raise ValueError(f'S{sample} {label} header mismatch {candidates}')
        sets=[[],[],[]]; formula_examples=[]; gaps=[]; last=None
        for row in range(start, 200):
            values=[cells.get(vc+str(row))]+[cells.get(c+str(row)) for c in current_cols]
            if all(type(x) is float for x in values):
                if last is not None and row!=last+1:
                    gaps.append([last,row])
                last=row
                for i in range(3): sets[i].append((values[0],values[i+1]))
                if len(formula_examples)<3:
                    for j in range(4,7):
                        addr=column(n+j)+str(row); item=cells.get(addr)
                        if isinstance(item,dict) and item['formula']:
                            formula_examples.append({'cell':addr, **item})
            elif any(type(x) is float for x in values):
                gaps.append(['partial',row])
        rr=[curve(p) for p in sets]
        out.append({'sample':sample,'concentration':label,'voltage_column':vc,'current_columns':current_cols,
                    'runs':rr,'gaps_or_partial_rows':gaps,'source_formula_examples':formula_examples[:3],
                    'mean_sampled_min_vi':statistics.mean(x['min_vi'] for x in rr),
                    'mean_sampled_max_vi':statistics.mean(x['max_vi'] for x in rr)})
    return out


def run(raw):
    if len(raw)>10_000_000 or hashlib.sha256(raw).hexdigest()!=SHA256:
        raise ValueError('archive hash mismatch')
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        safe_members(z)
        data=[]
        for s in SAMPLES:
            p=f'Data/Raw Data/I-V and Power/IV_S{s}/IV_S{s}.xlsx'
            data.extend(blocks(sheet(z.read(p),'Sheet1'),s))
        fig=sheet(z.read('Data/Figure_6.xlsx'),'Figure 6B')
        meta=sheet(z.read('Data/Raw Data/I-V and Power/Sample Description.xlsx'),'Tabelle1')
        return {'source_sha256':SHA256,'status':'signed numerical products only; units and instrument sign require qualification; not loaded energy',
                'blocks':data,'figure_6b':fig,'sample_description':meta,
                'excluded_extra_sheets':['S4 Sheet2','S7 LiCl'],'missing_primary_workbooks':['S2','S3']}


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('archive',type=Path); a=parser.parse_args()
    if a.archive.stat().st_size>10_000_000: raise ValueError('oversize')
    print(json.dumps(run(a.archive.read_bytes()),indent=2,allow_nan=False))
