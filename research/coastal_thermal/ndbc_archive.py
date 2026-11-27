"""Read a preserved NDBC 44258 text archive; no annualization or source-QC claim."""
import argparse
from collections import Counter
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation
import hashlib
import json
import math
from pathlib import Path
from statistics import mean, median

START = datetime(2014, 3, 4, tzinfo=timezone.utc)
END = datetime(2014, 4, 18, 22, tzinfo=timezone.utc)
SOURCE_BLOB = '0f5b64f362801781a08155843c4c200ffa019728'


def digest(raw):
    return hashlib.sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()


def summarize(pairs):
    if not pairs:
        return {'n': 0}
    ds = [s-a for a, s in pairs]
    ps = [float(d)**2/(273.15+float(max(a,s))) for (a,s),d in zip(pairs,ds)]
    return {'n': len(ds), 'mean_abs_delta_c': float(mean(map(abs, ds))),
            'median_abs_delta_c': float(median(map(abs, ds))),
            'max_abs_delta_c': float(max(map(abs,ds))),
            'mean_signed_delta_c': float(mean(ds)),
            'water_warmer_n': sum(d>0 for d in ds), 'air_warmer_n': sum(d<0 for d in ds),
            'equal_n': sum(d==0 for d in ds),
            'threshold_counts': {str(k):sum(abs(d)>=k for d in ds) for k in (2,5,8,10,15)},
            'scenario_mean_gross_w_m2': mean(ps), 'scenario_max_gross_w_m2': max(ps),
            'scenario_observed_hour_sum_wh_m2': sum(ps)}


def transition_screen(pairs, margin=Decimal('1.0')):
    if margin < 0:
        raise ValueError('negative thermal margin')
    # Strict bracketing of reservoir temperatures; not a magnetic output model.
    scores=[]
    for i in range(-200,201):
        tc=Decimal(i)/10
        sea=sum(a+margin<tc<s-margin for a,s in pairs)
        air=sum(s+margin<tc<a-margin for a,s in pairs)
        scores.append((tc,sea,air))
    best=max(s+a for _,s,a in scores)
    return {'margin_c':float(margin),'best_hours':best,
            'best_transition_c':[float(t) for t,s,a in scores if s+a==best] if best else [],
            'gadolinium_20c_hours':sum(s+a for t,s,a in scores if t==20),
            'status':'necessary reservoir bracketing only; no device output inferred'}


def analyze(raw, *, start=START, end=END, require_pin=True):
    if require_pin and digest(raw) != SOURCE_BLOB:
        raise ValueError('archive Git blob mismatch')
    if end < start or any(t.tzinfo != timezone.utc or t.minute or t.second or t.microsecond for t in (start,end)):
        raise ValueError('invalid UTC hourly window')
    lines = raw.decode('ascii').splitlines()
    header = lines[0].split() if lines else []
    if len(lines)<2 or header[:5] != ['#YY','MM','DD','hh','mm'] or header[13:16] != ['ATMP','WTMP','DEWP'] or lines[1].split()[13:16] != ['degC']*3:
        raise ValueError('unexpected NDBC columns or units')
    seen = {}
    counts = Counter()
    for line in lines[2:]:
        if not line.strip():
            continue
        counts['source_rows'] += 1
        x = line.split()
        try:
            if len(x)!=len(header):
                raise ValueError()
            t = datetime(*map(int,x[:5]),tzinfo=timezone.utc)
            if t.minute or not start<=t<=end:
                raise ValueError()
        except (ValueError,TypeError):
            counts['invalid_timestamp_or_row'] += 1
            continue
        seen.setdefault(t,[]).append(x)
    pairs = {}
    for t, records in seen.items():
        if len(records)!=1:
            counts['duplicate_timestamp_hours_excluded'] += 1
            continue
        x = records[0]
        try:
            a,s = map(Decimal,x[13:15])
            if not a.is_finite() or not s.is_finite():
                raise InvalidOperation()
        except InvalidOperation:
            counts['missing_or_invalid_pair'] += 1
            continue
        if not (-30<=a<=40 and Decimal('-2.2')<=s<=28):
            counts['screening_temperature_range'] += 1
            continue
        pairs[t]=(a,s)
        try:
            if math.isfinite(float(x[15])):
                counts['paired_dewpoint_hours'] += 1
        except ValueError:
            pass
    expected=int((end-start).total_seconds()/3600)+1
    return {'source_git_blob':digest(raw),'source_sha256':hashlib.sha256(raw).hexdigest(),
            'start_utc':start.isoformat(),'end_utc':end.isoformat(),'expected_hours':expected,
            'unrepresented_hours':expected-len(seen),'coverage':len(pairs)/expected,
            'counts':dict(counts),'overall':summarize(list(pairs.values())),
            'monthly':{str(m):summarize([p for t,p in pairs.items() if t.month==m]) for m in sorted({t.month for t in pairs})},
            'transition_screen':[transition_screen(list(pairs.values()),Decimal(m)) for m in ('0','0.5','1','2')],
            'status':'screened archived observations; source QC not independently established; no annual yield'}


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('archive',type=Path)
    args=parser.parse_args()
    print(json.dumps(analyze(args.archive.read_bytes()),indent=2,allow_nan=False))
