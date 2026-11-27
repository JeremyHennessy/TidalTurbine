"""Fixed-footprint linear source-pair screen; not a hydrovoltaic material model."""
import math


def _check(e1, e2, r1, r2, f):
    if not all(math.isfinite(x) for x in (e1,e2,r1,r2,f)) or min(r1,r2)<=0 or not 0<f<1:
        raise ValueError('invalid voltages, area-specific resistances or area fraction')


def pair(e1, e2, r1, r2, f=.5, *, align=True, leak_ratio=None):
    """1 m² total installed area, e in V, r in ohm m², results W/m².

    Each source has unchanged voltage and area-scaled resistance. The optional
    lumped terminal shunt R_leak/R_series is NOT a shared electrolyte model.
    Independent maximum-power conditioning is ideal and lossless.
    """
    _check(e1,e2,r1,r2,f)
    if leak_ratio is not None and (not math.isfinite(leak_ratio) or leak_ratio<=0):
        raise ValueError('invalid leakage ratio')
    a,b=(abs(e1),abs(e2)) if align else (e1,e2)
    R1,R2=r1/f,r2/(1-f)
    E=a+b
    Rs=R1+R2
    p1,p2=e1*e1/(4*r1),e2*e2/(4*r2)
    separate=f*p1+(1-f)*p2
    pseries=E*E/(4*Rs)
    factor=1 if leak_ratio is None else leak_ratio/(1+leak_ratio)
    G=1/R1+1/R2
    ep=(a/R1+b/R2)/G
    pparallel=ep*ep*G/4
    return {'series_voltage_v':E,'series_r_ohm_m2':Rs,
            'series_gross_w_m2':pseries,'series_shunted_load_w_m2':pseries*factor,
            'parallel_gross_w_m2':pparallel,'independent_w_m2':separate,
            'best_single_w_m2':max(p1,p2),'parallel_circulation_a_m2':(a-b)/Rs}


def optimum_series_fraction(r1,r2):
    _check(0,0,r1,r2,.5)
    return math.sqrt(r1)/(math.sqrt(r1)+math.sqrt(r2))


def required_voltage_multiplier(baseline_w_m2, target_w_m2, *, resistance_multiplier=1, leak_ratio=None):
    """Required factor on unchanged pair's total EMF to match target.

    Resistance multiplier and shunt ratio are independent hypothetical changes.
    Not a material interaction fit or claim of physical realizability.
    """
    if not all(math.isfinite(x) for x in (baseline_w_m2,target_w_m2,resistance_multiplier)) or baseline_w_m2<=0 or target_w_m2<0 or resistance_multiplier<=0:
        raise ValueError('invalid power target or resistance multiplier')
    if leak_ratio is not None and (not math.isfinite(leak_ratio) or leak_ratio<=0):
        raise ValueError('invalid leakage ratio')
    factor=1 if leak_ratio is None else leak_ratio/(1+leak_ratio)
    return math.sqrt(target_w_m2/baseline_w_m2*resistance_multiplier/factor)
