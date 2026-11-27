# CTEG-02 / THERMAL-001 — Halifax coastal thermal energy: resource gate

Date: 2026-11-27. Separate research workstream; no changes to turbine design, website, physical permissions or existing PR #8. Base main 72eed58ff22a8345c54be458238352b59ed2ca42.

## Measured-summary evidence (not independently qualified raw observations)

Environment and Climate Change Canada station 44258, 44.500 N / 63.400 W, 58 m water depth, via NDBC [station](https://www.ndbc.noaa.gov/station_page.php?station=44258) and [six-hour SAR averages](https://www.ndbc.noaa.gov/sar.php?station=44258). Retrieved visible table 2026-11-27. Station is distinct from Herring Cove. NDBC disclaims QC; SAR blocks contain differing numbers of observations, and air and water means are rounded to integer Fahrenheit. These are published means, not necessarily fully paired hourly observations. Do not treat SAR time labels as exact interval starts or apply them to Herring Cove.

Twenty block labels 2026-11-22 00Z through 2026-11-26 18Z: mean absolute water-air difference 3.80556 K; signed water-minus-air mean 2.30556 K; median absolute 4.16667 K; max 8.88889 K; water warmer 11, air warmer 9; counts >=2/5/8/10 K: 12/7/3/0. Independent arithmetic was executed with Python statistics.mean on the transcribed displayed summaries (Fahrenheit converted to Celsius; not archived third-party raw data).

| UTC label date | Number of blocks | Mean absolute gradient (K) | Conditional gross W/m² (see assumptions) |
|---|---:|---:|---:|
| Nov 22 | 4 | 1.111 | 0.00436 |
| Nov 23 | 4 | 2.222 | 0.02110 |
| Nov 24 | 4 | 2.778 | 0.03777 |
| Nov 25 | 4 | 7.639 | 0.21560 |
| Nov 26 | 4 | 5.278 | 0.09975 |

## ENGINEERING_ASSUMPTION / SIMULATION_RESULT — thermal screening

Define A as whole installed collection footprint, D = abs(T_sea - T_air), Th = max(T_sea,T_air)+273.15 K. Assume hot-side heat flow q/A = U*D with U=10 W/(m² K) and electrical efficiency equal to 0.10 of ambient Carnot limit D/Th. Gross P/A = U*0.10*D²/Th. Neither parameter is validated; no pumps/fans, electrical conversion, icing, standby or maintenance losses modeled. U and efficiency are not independently optimized design variables; this is a transparent sensitivity scenario, not a module design or universal upper bound. At zero gradient, output is zero. Reversing the reservoir temperatures retains modeled gross magnitude, not evidence of a functioning bidirectional device.

Five-day equal-block mean 0.07571578 W/m²; maximum 0.28014699 W/m²; treating each rounded block as constant for 6h gives nominal 9.08589 Wh/m² for these 120 hours. At 10 m², conditional gross mean 0.757 W; 100 m² 7.572 W. 1 W continuously at that *sample-average* density would require 13.21 m², ignoring storage and auxiliaries. These numbers are modeled, not generated electricity; this sample must not be annualized. At 1 W/m² sustained average and an illustrative value CAD 0.20/kWh, annual gross electricity value is CAD 1.752/m². Utility-scale economics unproven.

Published comparator: https://www.nature.com/articles/s44172-025-00542-y (2025), section Power in context: 2.05 mW still air and 6.7 mW with 1 m/s air at 30/22.5 C test reservoirs, reported 15 and 46 microW/cm² respectively (0.15 and 0.46 W/m² on paper's area basis, not full marine installation footprint). Low-temperature Halifax material suitability unknown. https://www.mdpi.com/2076-3417/13/4/2603, thermoelectric efficiency expression, selected text only. No novelty or performance claim for CTEG-02.

## Historical source and qualification

Primary: [COVE/SmartAtlantic Herring Cove dataset SMA_halifax](https://www.smartatlantic.ca/erddap/info/SMA_halifax/index.html), [station](https://www.smartatlantic.ca/station.php?id=halifax), [CC BY 4.0 catalogue](https://catalogue.cioosatlantic.ca/en/dataset/0fb1bc5e-0eb6-4dba-b494-0b80845b2030). Nominal 44.5559 N, -63.54446666666667 E; depth 35m, air sensor +3.5m, sea temperature -1m; station description start June 21 2017, metadata coverage start 2013-11-07 (conflict; do not assume pre-2017 position). Actual metadata includes air 83.6 C and sea -3.9 to 37.1 C and precise GPS outside site; qualify before analyzing. Station description mentions humidity/dewpoint but the reviewed SMA_halifax variable list does not expose them; humidity/evaporation not quantified. Source QC flag and maintenance history unknown. Direct archive access blocked here (DNS failure and web query access failure); no Herring Cove archive, checksum or annual result acquired. Alternate source: [2014 ocedata buoy data](https://dankelley.r-universe.dev/datasets), 1,078 rows per catalogue, not downloaded, and [44258 ERDDAP mirror](https://erddap.sensors.axds.co/erddap/info/gov-ndbc-44258/index.html), metadata discovery only. Do not combine distinct stations or historical versions silently.

The accompanying offline Python program emits source URL for one calendar year; it reads a locally saved native ERDDAP CSV, hashes it, reports missing/invalid/conflicting/out-of-region observations, bins valid co-recorded pairs into UTC hours, and reports monthly and annual observed-hour coverage and conditional thermal scores without extrapolation. Filters are engineering assumptions: air -30 to 40 C, sea -2.2 to 28 C, GPS within 2 km; re-evaluate with provider calibration/maintenance and source QC. For multiple distinct records within an hour, use paired means; this suppresses sub-hour variation; evaluate cadence sensitivity. Duplicate valid exact times collapse, conflicting valid temperatures at same time excluded. Raw source not retained in repo. No humidity model or forecast.

Run from repository root:
```sh
cd research/coastal_thermal
python -m unittest -v test_halifax_coastal_thermal
python halifax_coastal_thermal.py 2025  # prints bounded source URL
# save official CSV outside repo, then:
python halifax_coastal_thermal.py 2025 /absolute/path/to/halifax-2025.csv
```
Local tests on isolated candidate: 4 passed, source-independent only; script SHA256 7a45d9088147890e2f08493f07a1198bdf4869de173c4c90be7eefd6a87a1c81; tests SHA256 a0ce0c774522118fafe790ea727652d0a35de2e4c67822c18bbc39485a033d3a. Existing full repository checks and remote CI not yet confirmed. Unit fixtures do not establish provider schema validity.

## DESIGNED_HYPOTHESIS — staged decision

Comparator: a conventional reversible thermoelectric module with passive sea- and air-side thermal interfaces versus matched same-footprint evaporative or radiative enhancement, plus a disconnected/equilibrium control. Mechanism: natural temperature gradient, not tides, wave capture or salinity mixing. Falsifiers: net energy <= 0 over balanced stored-energy period, failure to meet sensor budget, no improvement versus matched baseline, uncompetitive installed and service cost. Evidence required: complete paired multi-year time series (2018–2025 requested range), hourly coverage by month with provider quality lineage and site measurements, humidity/dew point source if evaporation assessed, measured heat flux, junction temperatures, load-sweeps, power-conditioning and storage losses, freeze/thaw and corrosion, independent replicate and lifetime/maintenance model.

First bench target (assumption, not a readiness claim): small dry sealed bidirectional TEG and two controlled reservoirs, no marine discharge or physical test yet; 1 mW average net sensor budget as test target, measured actual load and balanced energy. Gate before scale: demonstrate sustained net output per whole footprint; compare with ordinary small solar plus storage on cost/reliability, investigate co-location with existing infrastructure only if justified. No site visits, purchases, external contacts, permits or physical tests authorized/performed. Preserve Mi'kmaq rights/engagement, fisheries, marine-use, DFO monitoring, provincial/federal permitting gates. Bulk-grid generation is not selected.
