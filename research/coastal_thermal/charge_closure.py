"""Diagnostic charge bounds, not an attributed device mechanism or power model."""
import math

R = 8.314462618
F = 96485.33212


def agcl_offset_v(temp_c, activity_left, activity_right):
    """E_right - E_left for ideal Ag/AgCl half-cells at the same temperature.

    Activities are dimensionless, not concentrations. Excludes liquid-junction,
    membrane, polarization and mixed-potential terms. No power claim.
    """
    if not all(math.isfinite(x) for x in (temp_c, activity_left, activity_right)) or temp_c <= -273.15 or min(activity_left, activity_right) <= 0:
        raise ValueError('invalid temperature or activity')
    return R * (temp_c + 273.15) / F * (math.log(activity_left) - math.log(activity_right))


def faradaic_inventory(current_density_a_m2, hours, molar_mass_g_mol, electrons=1):
    """Equivalent one-way transformation for constant current, per area basis.

    Does not imply actual consumption; regeneration and alternate pathways
    must be resolved independently. This is a charge, not an energy balance.
    """
    if not all(math.isfinite(x) for x in (current_density_a_m2, hours, molar_mass_g_mol, electrons)) or min(current_density_a_m2, hours) < 0 or min(molar_mass_g_mol, electrons) <= 0:
        raise ValueError('invalid inventory input')
    q = current_density_a_m2 * hours * 3600
    return {'charge_c_m2': q, 'equivalent_mol_m2': q/(electrons*F),
            'equivalent_g_m2': q*molar_mass_g_mol/(electrons*F)}


def capacitor_bound(capacitance_f, voltage_v):
    """Finite ideal capacitor initially charged to V and discharged to zero."""
    if not all(math.isfinite(x) for x in (capacitance_f, voltage_v)) or capacitance_f < 0:
        raise ValueError('invalid capacitance or voltage')
    return {'charge_c': capacitance_f*abs(voltage_v),
            'energy_j': .5*capacitance_f*voltage_v**2}
