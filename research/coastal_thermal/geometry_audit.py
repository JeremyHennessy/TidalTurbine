"""Descriptive geometry contrasts in CTEG-IV-007, not qualified power."""
import itertools
import json
import math
from pathlib import Path
from statistics import mean

GEOMETRY = {1:(530,1.23),4:(450,1.23),5:(530,2.3),6:(500,2.3),7:(480,2.3),8:(450,2.3),9:(530,4.4),10:(500,4.4),11:(480,4.4),12:(450,4.4)}
CONDITIONS = ('1 mM KCl','100 mM KCl','1 M KCl')
SHA = 'e1dcef4da16126cdf58c8cd5c7d52e312b43ff65f7e1c571b0bac7982a19f27e'


def audit(data):
    if data.get('schema') != 'CTEG-IV-007' or data.get('source',{}).get('sha256') != SHA:
        raise ValueError('unexpected source lineage')
    blocks = data['blocks']
    by = {}
    for b in blocks:
        key = (b['sample'], b['concentration'])
        if key in by or key[0] not in GEOMETRY or len(b['runs']) != 3:
            raise ValueError('unexpected block or run count')
        vals = [r['min_vi'] for r in b['runs']]
        if not all(math.isfinite(v) for v in vals) or not math.isclose(mean(vals), b['mean_sampled_min_vi'],rel_tol=1e-12,abs_tol=1e-20):
            raise ValueError('inconsistent extrema')
        by[key] = b
    if len(by) != 71 or any((s,c) not in by for s in GEOMETRY for c in CONDITIONS):
        raise ValueError('incomplete geometry source')
    duplicates = [[a['sample'],a['concentration'],b['sample'],b['concentration']]
                  for a,b in itertools.combinations(blocks,2) if a['runs'] == b['runs']]
    flagged = {b['sample'] for b in blocks if b['gaps_or_partial_rows']}
    flagged.update(s for a,_,b,_ in duplicates for s in (a,b))
    def metric(s,c):
        return -by[s,c]['mean_sampled_min_vi']
    def ratio(s,t,c):
        den = metric(t,c)
        if den <= 0 or metric(s,c) <= 0:
            raise ValueError('ratio needs strictly negative signed minima')
        return metric(s,c)/den
    ratios = []
    for s in GEOMETRY:
        if s not in flagged:
            a,b = (metric(s,c) for c in CONDITIONS[:2])
            if a <= 0 or b <= 0:
                raise ValueError('nonpositive magnitude')
            ratios.append({'sample':s,'ratio_100mM_to_1mM':b/a})
    return {'source_sha256':SHA,'status':'descriptive negative signed-product magnitude only; not output power or causal inference',
            'duplicate_summaries':duplicates,'excluded_samples_sensitivity':sorted(flagged),
            'within_sample_ratios':ratios,
            'geometry_contrasts':[{'samples':[s,t],'condition':c,'ratio':ratio(s,t,c)}
                                  for s,t in [(8,6),(12,10),(12,4),(12,8)] for c in CONDITIONS[:2]],
            'all_samples':[{'sample':s,'diameter_nm':g[0],'height_um':g[1],
                            'negative_extremum_magnitude':{c:metric(s,c) for c in CONDITIONS},
                            'flagged':s in flagged} for s,g in GEOMETRY.items()]}


if __name__ == '__main__':
    p = Path(__file__).resolve().parents[2]/'reports/CTEG-IV-007.json'
    print(json.dumps(audit(json.loads(p.read_text())),indent=2,allow_nan=False))
