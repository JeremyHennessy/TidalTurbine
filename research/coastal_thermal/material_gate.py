"""Conditional sizing and Faraday audit, not a marine yield or proof of mechanism."""
import math

FARADAY_C_MOL = 96485.33212


def _positive(value, name):
    if not math.isfinite(value) or value <= 0:
        raise ValueError(name + ' must be positive and finite')
    return value


def oxidation_charge_c(mass_g, molar_mass_g_mol, electrons):
    """Stoichiometric charge ceiling for one specified oxidation pathway."""
    _positive(molar_mass_g_mol, 'molar mass')
    _positive(electrons, 'electrons')
    if not math.isfinite(mass_g) or mass_g < 0:
        raise ValueError('mass must be nonnegative and finite')
    return mass_g / molar_mass_g_mol * electrons * FARADAY_C_MOL


def equivalent_mass_g(charge_c, molar_mass_g_mol, electrons):
    """Mass equivalent at 100% collection; not an inferred cause or loss."""
    if not math.isfinite(charge_c) or charge_c < 0:
        raise ValueError('charge must be nonnegative and finite')
    return charge_c / oxidation_charge_c(1, molar_mass_g_mol, electrons)


def constant_load_charge_c(power_w, voltage_v, hours):
    _positive(voltage_v, 'voltage')
    if not all(math.isfinite(v) and v >= 0 for v in (power_w, hours)):
        raise ValueError('invalid load power or duration')
    return power_w / voltage_v * hours * 3600


def footprint_density(peak_w_m2, packing, mean_to_peak, delivery):
    """Assumed single-layer active-to-footprint, temporal and delivery factors."""
    if not math.isfinite(peak_w_m2) or peak_w_m2 < 0:
        raise ValueError('invalid power density')
    if not all(math.isfinite(x) and 0 <= x <= 1 for x in (packing, mean_to_peak, delivery)):
        raise ValueError('factors must be finite fractions')
    return peak_w_m2 * packing * mean_to_peak * delivery


def area_for_load_m2(load_w, density_w_m2):
    _positive(load_w, 'load')
    if not math.isfinite(density_w_m2) or density_w_m2 < 0:
        raise ValueError('invalid density')
    return None if density_w_m2 == 0 else load_w / density_w_m2
