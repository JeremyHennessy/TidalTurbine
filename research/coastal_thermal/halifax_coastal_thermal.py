"""CTEG-02 resource screen. Not a device model or an annual forecast."""
import argparse
import calendar
import csv
import hashlib
import io
import json
import math
import statistics
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path

FIELDS = ('time', 'air_temp_avg', 'surface_temp_avg', 'precise_lat', 'precise_lon')
SITE = (44.5559, -63.54446666666667)
BASE = 'https://www.smartatlantic.ca/erddap/tabledap/SMA_halifax.csv?'


def source_url(year):
    return BASE + ','.join(FIELDS) + f'&time%3E%3D{year}-01-01T00:00:00Z&time%3C{year+1}-01-01T00:00:00Z'


def distance_km(lat, lon):
    p, q = map(math.radians, (SITE[0], lat))
    a = math.sin((q-p)/2)**2 + math.cos(p)*math.cos(q)*math.sin(math.radians(lon-SITE[1])/2)**2
    return 12742 * math.asin(math.sqrt(min(1, a)))


def power_screen(air, sea, u=10.0, fraction=0.1):
    # Assumed hot-side heat input per footprint = u*abs(delta T).
    # Electrical efficiency = fraction of ambient Carnot efficiency.
    # Neither parameter is fitted; excludes parasitic losses and downtime.
    if not all(math.isfinite(x) for x in (air, sea, u, fraction)) or min(air, sea) <= -273.15 or u < 0 or not 0 <= fraction <= 1:
        raise ValueError('invalid thermal-screen inputs')
    delta = abs(sea-air)
    return u * fraction * delta**2 / (273.15 + max(air, sea))


def summary(pairs):
    if not pairs:
        return {'n': 0, 'mean_abs_delta_c': None, 'scenario_mean_gross_w_m2': None}
    ds = [s-a for a, s in pairs]
    return {'n': len(ds), 'mean_abs_delta_c': statistics.mean(map(abs, ds)),
            'max_abs_delta_c': max(map(abs, ds)), 'water_warmer_n': sum(d > 0 for d in ds),
            'air_warmer_n': sum(d < 0 for d in ds),
            'threshold_counts': {str(k): sum(abs(d) >= k for d in ds) for k in (2, 5, 8, 10)},
            'scenario_mean_gross_w_m2': statistics.mean(power_screen(a, s) for a, s in pairs)}


def screen(raw, year):
    reader = csv.DictReader(io.StringIO(raw.decode('utf-8-sig')))
    if not reader.fieldnames or any(f not in reader.fieldnames for f in FIELDS):
        raise ValueError('required ERDDAP columns missing')
    units = next(reader, None)
    if not units or units['air_temp_avg'] != 'degree_C' or units['surface_temp_avg'] != 'degree_C' or units['time'] != 'UTC':
        raise ValueError('expected ERDDAP UTC/Celsius units row')
    accepted = defaultdict(set)
    rejected = Counter()
    for row in reader:
        try:
            t = datetime.fromisoformat(row['time'].replace('Z', '+00:00'))
            if t.utcoffset() is None:
                raise ValueError('timezone required')
            t = t.astimezone(timezone.utc)
            a, s, lat, lon = (float(row[f]) for f in FIELDS[1:])
            if not all(math.isfinite(v) for v in (a, s, lat, lon)):
                raise ValueError('nonfinite')
        except (ValueError, TypeError, AttributeError, KeyError):
            rejected['invalid_or_missing'] += 1
            continue
        if t.year != year:
            rejected['outside_year'] += 1
        elif not (-30 <= a <= 40 and -2.2 <= s <= 28):
            rejected['screening_temperature_range'] += 1
        elif not (-90 <= lat <= 90 and -180 <= lon <= 180) or distance_km(lat, lon) > 2:
            rejected['screening_position'] += 1
        else:
            accepted[t].add((a, s))
    hourly = defaultdict(list)
    for t, values in accepted.items():
        if len(values) != 1:
            rejected['conflicting_timestamp_groups'] += 1
            continue
        hourly[t.replace(minute=0, second=0, microsecond=0)].append(next(iter(values)))
    pairs = {t: (statistics.mean(x[0] for x in v), statistics.mean(x[1] for x in v)) for t, v in hourly.items()}
    months = {}
    for m in range(1, 13):
        selected = [p for t, p in pairs.items() if t.month == m]
        expected = 24 * calendar.monthrange(year, m)[1]
        months[str(m)] = {**summary(selected), 'expected_hours': expected, 'coverage': len(selected)/expected}
    expected = 24 * (366 if calendar.isleap(year) else 365)
    return {'source_url': source_url(year), 'input_sha256': hashlib.sha256(raw).hexdigest(),
            'year': year, 'source_qc': 'not independently verified; engineering filters only',
            'status': 'resource screen only; no annual yield inferred',
            'rejected': dict(rejected), 'expected_hours': expected, 'coverage': len(pairs)/expected,
            'overall': summary(list(pairs.values())), 'months': months}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('year', type=int)
    p.add_argument('csv_file', type=Path, nargs='?')
    args = p.parse_args()
    if args.csv_file is None:
        print(source_url(args.year))
    else:
        print(json.dumps(screen(args.csv_file.read_bytes(), args.year), indent=2, allow_nan=False))


if __name__ == '__main__':
    main()
