"""Inverse feasibility screen for a passive, linear reciprocal flow converter."""
import math


def _finite(*values):
    if not all(math.isfinite(x) for x in values):
        raise ValueError('nonfinite input')


def coefficients(h_open, nu, g):
    """Per membrane face: open-circuit hydraulic permeance, V/Pa, S/m2.

    Recover short-circuit H and reciprocal M from same-state measurements.
    Assumes the membrane, not electrodes or a full system, is the boundary.
    """
    _finite(h_open, nu, g)
    if h_open <= 0 or g <= 0:
        raise ValueError('positive permeance and conductance required')
    m = nu*g
    h = h_open + nu*m
    _finite(m, h)
    z = nu*m/h
    if not 0 <= z < 1:
        raise ValueError('degenerate coupling')
    return {'h_short': h, 'm': m, 'g': g, 'z': z,
            'beta': nu*m/h_open, 'eta_max': eta_max(z)}


def eta_max(z):
    _finite(z)
    if not 0 <= z < 1:
        raise ValueError('strictly passive coupling required')
    s = math.sqrt(1-z)
    return z/(1+s)**2


def operating_point(h, m, g, pressure_pa, flux_cap_m_s, area_fraction, x):
    """Per installed evaporation area; f membrane/installed area, x=V/Voc.

    Pressure and flux are simultaneous caps, not independently guaranteed.
    No external charge closure, heat balance or electrical auxiliary model.
    """
    _finite(h, m, g, pressure_pa, flux_cap_m_s, area_fraction, x)
    if h <= 0 or g <= 0 or pressure_pa < 0 or flux_cap_m_s < 0 or not 0 < area_fraction <= 1 or not 0 <= x <= 1:
        raise ValueError('invalid operating point')
    z = (m/g)*(m/h)
    if not 0 <= z < 1:
        raise ValueError('nonpassive coefficients')
    effective_h = area_fraction*h*(1-z*x)
    dp = min(pressure_pa, flux_cap_m_s/effective_h)
    j = effective_h*dp
    v = x*m*dp/g
    i = area_fraction*m*dp*(1-x)
    p = v*i
    hydraulic = j*dp
    return {'dp_pa': dp, 'flux_m_s': j, 'voltage_v': v, 'current_a_m2': i,
            'gross_w_m2': p, 'hydraulic_w_m2': hydraulic,
            'eta': p/hydraulic if hydraulic else 0.0}


def requirement(target_w_m2, flux_kg_m2_h, head_pa, *, delivery=.6, density=1000, auxiliary_w_m2=0):
    """Necessary optimistic bound, ideal load efficiency, no other losses.

    Head must be independently capped by capillarity, chemical potential,
    and material limits. Flux is per total installed evaporation area.
    """
    _finite(target_w_m2, flux_kg_m2_h, head_pa, delivery, density, auxiliary_w_m2)
    if target_w_m2 <= 0 or min(flux_kg_m2_h, head_pa, auxiliary_w_m2) < 0 or not 0 < delivery <= 1 or density <= 0:
        raise ValueError('invalid inverse target')
    j = flux_kg_m2_h/(3600*density)
    hpower = j*head_pa
    if hpower == 0:
        return {'hydraulic_w_m2': hpower, 'eta_required': None, 'z_required': None, 'status': 'no_resource'}
    eta = (target_w_m2+auxiliary_w_m2)/(delivery*hpower)
    if eta >= 1:
        return {'hydraulic_w_m2': hpower, 'eta_required': eta, 'z_required': None, 'status': 'infeasible_even_ideal_passive'}
    z = 4*eta/(1+eta)**2
    return {'hydraulic_w_m2': hpower, 'eta_required': eta, 'z_required': z,
            'x_at_eta_max': (1+eta)/2, 'status': 'necessary_only'}
