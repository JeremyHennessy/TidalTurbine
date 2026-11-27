"""Ideal linear electrokinetic screen; not a CVG vapour-bilayer model."""
import math

F = 96485.33212
R = 8.314462618
MW = 0.01801528


def screen(radius_nm, conductivity, ionic_m, *, area_fraction=1.0,
           flux_kg_m2_h=0.1, rh=0.8, activity=0.98, temp_c=10.0,
           length_m=1e-4, porosity=0.3, zeta_v=0.025,
           viscosity=0.0013, permittivity=7.4e-10, gamma=0.074,
           cos_theta=1.0, surface_s=0.0, head_fraction=1.0):
    """Matched electrical load at each operating pressure; per evaporating area.

    Straight cylindrical pores, thin EDL, ideal 1:1 electrolyte, fixed zeta.
    Surface conductance optional; no concentration polarization or charge-loop model.
    Actual flow is capped by both imposed flux opportunity and available pressure.
    """
    values = (radius_nm, conductivity, ionic_m, area_fraction, flux_kg_m2_h,
              rh, activity, temp_c, length_m, porosity, zeta_v, viscosity,
              permittivity, gamma, cos_theta, surface_s, head_fraction)
    if not all(math.isfinite(x) for x in values):
        raise ValueError('nonfinite parameter')
    if min(radius_nm, conductivity, ionic_m, length_m, viscosity, permittivity, gamma) <= 0 or temp_c <= -273.15:
        raise ValueError('invalid positive material parameter')
    if not (0 < area_fraction <= 1 and 0 < porosity <= 1 and 0 < rh <= 1 and 0 < activity <= 1 and 0 <= cos_theta <= 1 and 0 <= head_fraction <= 1 and flux_kg_m2_h >= 0 and surface_s >= 0):
        raise ValueError('invalid fraction or flux')
    r = radius_nm * 1e-9
    t = temp_c + 273.15
    debye = math.sqrt(permittivity * R * t / (2 * F**2 * ionic_m * 1000))
    if radius_nm < 10 or r / debye < 10:
        return {'status': 'outside_thin_edl_screen', 'debye_nm': debye * 1e9}
    h = porosity * r*r / (8 * viscosity * length_m)
    m = porosity * permittivity * abs(zeta_v) / (viscosity * length_m)
    g = porosity * (conductivity + 2 * surface_s / r) / length_m
    z = m*m / (h*g)
    if not 0 <= z < 1:
        return {'status': 'nonpassive_approximation', 'coupling_z': z}
    rho = 1000.0  # assumed kg/m3, not measured seawater density
    w = max(0.0, R/MW*t*math.log(activity/rh))
    cap = head_fraction * min(2*gamma*cos_theta/r, rho*w)
    j_requested = flux_kg_m2_h / (3600*rho)
    h_matched = h*(1-z/2)
    f_opt = min(1.0, j_requested/(h_matched*cap)) if cap and j_requested else None
    dp = min(cap, j_requested/(area_fraction*h_matched))
    j = area_fraction*h_matched*dp
    v = m*dp/(2*g)
    i = area_fraction*m*dp/2
    p = v*i
    hydraulic = j*dp
    vapour = j*rho*w
    return {'status': 'conditional_screen', 'debye_nm': debye*1e9,
            'coupling_z': z, 'pressure_cap_pa': cap, 'pressure_pa': dp,
            'matched_load_voltage_v': v, 'current_a_m2': i,
            'ionic_load_w_m2': p, 'hydraulic_w_m2': hydraulic,
            'vapour_work_w_m2': vapour, 'actual_flux_kg_m2_h': j*rho*3600,
            'ideal_area_fraction': f_opt}
