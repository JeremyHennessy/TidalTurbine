"""2025 Shearwater atmospheric and optional Herring Cove paired proxy screen.
Not a marine field forecast; no missing-hour imputation or salt/charge closure.
"""
import calendar
import csv
import hashlib
import io
import math
from collections import Counter, defaultdict
from datetime import datetime, timedelta, timezone
from statistics import mean

LST = timezone(timedelta(hours=-4))
YEAR = 2025
START = datetime(YEAR, 1, 1, tzinfo=LST).astimezone(timezone.utc)
END = datetime(YEAR+1, 1, 1, tzinfo=LST).astimezone(timezone.utc)
R = 8.314462618/.01801528
RHO = 1000.
LATENT = 2.48e6
ACTIVITY = .98
COLS = ('time','air_temp_avg','surface_temp_avg','wind_spd_avg','precise_lat','precise_lon')


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def saturation_pa(t):
    return 610.8*math.exp(17.27*t/(t+237.3))


def power(t_air, rh, wind, suction, *, t_sea=None, h_water=0.):
    """Solve a simplified dark, sensible-heat/evaporation steady balance.
    Direct saline path only, fixed activity, assumed passive suction capability.
    Exclude subzero air or nonpositive leaf solution conservatively (not a freeze prediction).
    """
    values = (t_air,rh,wind,suction,h_water)
    if not all(math.isfinite(x) for x in values) or not -30<=t_air<=40 or not 0<rh<=1 or not 0<=wind<=40 or suction<0 or h_water<0 or (h_water and (t_sea is None or not math.isfinite(t_sea) or not -2.2<=t_sea<=28)):
        raise ValueError('invalid climate/model input')
    if t_air<=0:
        return 0.,'cold_air_excluded'
    tw = t_air if not h_water else t_sea
    k = .005+.002*min(wind,10.)  # m/s, deliberately assumed, not measured
    ha = 1200.*k  # W/(m2 K), approximate heat/mass transfer analogy
    ea = rh*saturation_pa(t_air)
    def flux(t):
        ps = ACTIVITY*saturation_pa(t)*math.exp(-suction/(RHO*R*(t+273.15)))
        return k*max(0.,ps-ea)/(R*((t+t_air)/2+273.15))
    def residual(t):
        return ha*(t_air-t)+h_water*(tw-t)-LATENT*flux(t)
    high=max(t_air,tw); low=0.
    if residual(low)<=0:
        return 0.,'leaf_freeze_gate'
    for _ in range(30):
        mid=(low+high)/2
        if residual(mid)>0: low=mid
        else: high=mid
    t=(low+high)/2
    j=flux(t)/RHO
    head=max(0.,suction-RHO*9.80665*.1-1e12*j)
    p=j*head*.14*.6
    return p,'positive' if p>0 else 'no_positive_flow'


def screen(t,rh,w,cap,sea=None,water_h=0.):
    # Hour-by-hour ideal choice among fixed suction candidates, not a realizable controller.
    candidates=[power(t,rh,w,cap*i/20,t_sea=sea,h_water=water_h) for i in range(21)]
    return max(candidates,key=lambda x:x[0])


def land(raw, month):
    reader=csv.DictReader(io.StringIO(raw.decode('utf-8-sig')))
    required=('Climate ID','Station Name','Date/Time (LST)','Temp (°C)','Rel Hum (%)','Wind Spd (km/h)','Temp Flag','Rel Hum Flag','Wind Spd Flag')
    if not reader.fieldnames or not all(k in reader.fieldnames for k in required):
        raise ValueError('ECCC CSV schema mismatch; columns '+repr(reader.fieldnames)[:300])
    out={}; bad=Counter(); seen=set(); duplicate=set()
    for r in reader:
        if any(r.get(k) is None for k in required):
            bad['malformed_or_short_row']+=1; continue
        if r['Climate ID']!='8205092' or r['Station Name'].upper().strip()!='SHEARWATER RCS':
            raise ValueError('wrong station')
        t=datetime.strptime(r['Date/Time (LST)'],'%Y-%m-%d %H:%M').replace(tzinfo=LST)
        if t.year!=YEAR or t.month!=month or t.minute:
            raise ValueError('unexpected timestamp')
        t=t.astimezone(timezone.utc)
        if t in seen:
            duplicate.add(t); bad['duplicate_rows']+=1
        seen.add(t)
        if any(r[k].strip() for k in ('Temp Flag','Rel Hum Flag','Wind Spd Flag')):
            bad['flagged']+=1; continue
        try:
            a,h,w=(float(r[k]) for k in ('Temp (°C)','Rel Hum (%)','Wind Spd (km/h)'))
            if not all(math.isfinite(x) for x in (a,h,w)) or not (-30<=a<=40 and 0<h<=100 and 0<=w<=144): raise ValueError()
        except (ValueError,TypeError):
            bad['invalid_or_missing']+=1; continue
        out[t]=(a,h/100,w/3.6)
    for t in duplicate: out.pop(t,None)
    return out,dict(bad),len(seen)


def marine(raw):
    reader=csv.DictReader(io.StringIO(raw.decode('utf-8-sig')))
    if not reader.fieldnames or not all(k in reader.fieldnames for k in COLS):
        raise ValueError('ERDDAP CSV schema mismatch; columns '+repr(reader.fieldnames)[:300])
    units=next(reader,None)
    if not units or any(units[k]!=u for k,u in zip(COLS,('UTC','degree_C','degree_C','m s-1','degrees_north','degrees_east'))):
        raise ValueError('ERDDAP units mismatch '+repr(units)[:400])
    # Timestamp duplicate/conflict guard; use means within UTC hours after location screen.
    times=defaultdict(set); bad=Counter()
    for r in reader:
        try:
            t=datetime.fromisoformat(r['time'].replace('Z','+00:00'))
            if t.tzinfo is None: raise ValueError()
            t=t.astimezone(timezone.utc)
            a,s,w,lat,lon=(float(r[k]) for k in COLS[1:])
            if not all(math.isfinite(x) for x in (a,s,w,lat,lon)): raise ValueError()
        except (ValueError,TypeError):
            bad['invalid_or_missing']+=1; continue
        if not START<=t<END: bad['outside_window']+=1; continue
        if not(-30<=a<=40 and -2.2<=s<=28 and 0<=w<=40): bad['range']+=1; continue
        if math.hypot((lat-44.5559)*111.2,(lon+63.5444666667)*111.2*math.cos(math.radians(44.5559)))>2:
            bad['position']+=1; continue
        times[t].add((a,s,w))
    hours=defaultdict(list)
    for t,v in times.items():
        if len(v)!=1: bad['conflicting_timestamp']+=1; continue
        hours[t.replace(minute=0,second=0,microsecond=0)].append(next(iter(v)))
    return {t:tuple(mean(x[i] for x in vals) for i in range(3)) for t,vals in hours.items()},dict(bad)


def summarize(rows, marine_rows=None):
    # Sum only screened hours, retain monthly denominator; land and marine are distinct.
    paired=marine_rows is not None
    selected={t:r for t,r in rows.items() if not paired or t in marine_rows}
    monthly={}
    for month in range(1,13):
        expected=calendar.monthrange(YEAR,month)[1]*24
        data=[(t,r) for t,r in selected.items() if t.astimezone(LST).month==month]
        out={'hours':len(data),'expected_hours':expected,'coverage':len(data)/expected}
        if data:
            out.update(mean_temp_c=mean(r[0] for _,r in data),mean_rh_percent=mean(100*r[1] for _,r in data),mean_wind_m_s=mean(r[2] for _,r in data),rh_ge_95_hours=sum(r[1]>=.95 for _,r in data),air_le_0_hours=sum(r[0]<=0 for _,r in data))
            for cap in (1e6,5e6):
                pp=[screen(*r,cap,sea=marine_rows[t][1] if paired else None,water_h=10. if paired else 0.)[0] for t,r in data]
                out[str(int(cap/1e6))+'MPa']={'observed_hour_energy_wh_m2':sum(pp),'mean_mw_m2':1000*mean(pp),'positive_hours':sum(p>0 for p in pp),'ge_1mW_hours':sum(p>=.001 for p in pp)}
            if paired: out['mean_sea_c']=mean(marine_rows[t][1] for t,_ in data)
        monthly[str(month)]=out
    return {'mode':'cross_station_seawater_heat_proxy' if paired else 'land_air_only_proxy','hours':len(selected),'expected_hours':8760,'coverage':len(selected)/8760,'months':monthly,'status':'conditional observed-hour scenario; not measured electrical output or qualified annual site forecast'}
