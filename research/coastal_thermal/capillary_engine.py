"""Isothermal capillary resource screen, not a validated marine generator."""
import math

R_V = 8.314462618 / 0.01801528


def state(tension_pa, *, temp_c=10., rh=.8, feed_activity=.98, separated=False,
          mass_transfer_m_s=.02, sat_vapour_kg_m3=.00939, density=1000.,
          lift_m=.1, supply_resistance=1e12, heat_cap_w_m2=60.,
          latent_j_kg=2.48e6, efficiency=.14, delivery=.6):
    """Tension is total leaf suction relative to ambient reservoir pressure.

    Feed activity is held fixed, and separated means ideal salt rejection.
    All rates use a common installed-area basis. No phase-change heat model,
    membrane compaction, electrochemical closure, or cavitation prediction.
    """
    vals=(tension_pa,temp_c,rh,feed_activity,mass_transfer_m_s,sat_vapour_kg_m3,
          density,lift_m,supply_resistance,heat_cap_w_m2,latent_j_kg,efficiency,delivery)
    if not all(math.isfinite(x) for x in vals) or temp_c < 0 or min(tension_pa,mass_transfer_m_s,lift_m,supply_resistance,heat_cap_w_m2)<0 or min(sat_vapour_kg_m3,density,latent_j_kg)<=0 or not (0<rh<=1 and 0<feed_activity<=1 and 0<=efficiency<=1 and 0<=delivery<=1):
        raise ValueError('invalid isothermal liquid-water scenario')
    k=density*R_V*(temp_c+273.15)
    a=1. if separated else feed_activity
    osmotic=-k*math.log(feed_activity) if separated else 0.
    gravity=density*9.80665*lift_m
    flux=min(mass_transfer_m_s*sat_vapour_kg_m3*max(0.,a*math.exp(-tension_pa/k)-rh),heat_cap_w_m2/latent_j_kg)
    # Candidate state only: reject if prescribed evaporative flux cannot be supplied.
    q=flux/density
    head=tension_pa-osmotic-gravity-supply_resistance*q
    feasible=head>=0 and q>0
    hydraulic=q*head if feasible else 0.
    return {'status':'conditional_candidate' if feasible else 'no_qualified_positive_flow',
            'tension_pa':tension_pa,'osmotic_pa':osmotic,'gravity_pa':gravity,
            'converter_head_pa':max(0.,head),'candidate_flux_kg_m2_h':flux*3600,
            'hydraulic_w_m2':hydraulic,'delivered_w_m2':hydraulic*efficiency*delivery}


def sweep(cap_pa, *, steps=2000, **kw):
    if not math.isfinite(cap_pa) or cap_pa<0 or not isinstance(steps,int) or not 1<=steps<=100000:
        raise ValueError('invalid sweep')
    best=state(0.,**kw)
    for i in range(1,steps+1):
        p=state(cap_pa*i/steps,**kw)
        if p['delivered_w_m2']>best['delivered_w_m2']:
            best=p
    return best


def salt_pe(flux_kg_m2_h, length_m, area_fraction, diffusivity_m2_s, density=1000.):
    """Steady 1D no-solute-exit advection/diffusion model, constant coefficients.

    Effective D uses the full liquid-path area basis, not pore-liquid velocity.
    exp(Pe) is a formal ratio, not a prediction beyond dilute single-phase validity.
    """
    vals=(flux_kg_m2_h,length_m,area_fraction,diffusivity_m2_s,density)
    if not all(math.isfinite(x) for x in vals) or min(flux_kg_m2_h,length_m)<0 or not 0<area_fraction<=1 or min(diffusivity_m2_s,density)<=0:
        raise ValueError('invalid salt path')
    return flux_kg_m2_h/(3600*density)*length_m/(area_fraction*diffusivity_m2_s)
