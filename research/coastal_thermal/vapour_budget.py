"""Isothermal vapour work screen, not a local energy forecast."""
import math

R_WATER = 8.314462618 / 0.01801528  # J/(kg K)


def vapour_work(temp_c, rh, activity=0.98):
    """Maximum reversible chemical work per kg transferred at equal T.

    Relative humidity is a fraction, activity is an assumed liquid water
    activity. Return zero for no forward evaporation driving force.
    Non-isothermal conditions require a different coupled energy balance.
    """
    if not all(math.isfinite(v) for v in (temp_c, rh, activity)) or temp_c <= -273.15 or not 0 < rh <= 1 or not 0 < activity <= 1:
        raise ValueError('invalid reservoir temperature, humidity or activity')
    return max(0.0, R_WATER * (temp_c + 273.15) * math.log(activity / rh))


def gross_screen(temp_c, rh, flux_kg_m2_h, fraction=0.1, activity=0.98):
    """Assumed simultaneous mass flux and fraction of reversible work.

    An engine changes evaporation rate; this is a conditional scenario,
    not a guaranteed achievable flux or additive heat/evaporation yield.
    """
    if not all(math.isfinite(v) for v in (flux_kg_m2_h, fraction)) or flux_kg_m2_h < 0 or not 0 <= fraction <= 1:
        raise ValueError('invalid mass flux or conversion fraction')
    return vapour_work(temp_c, rh, activity) * flux_kg_m2_h * fraction / 3600
