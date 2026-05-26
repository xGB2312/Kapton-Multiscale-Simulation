# Kapton AO-UV-Microdebris Multiscale Simulation Result

## LAMMPS ReaxFF AO aging

Force field:

- `CHONSSiNaFZr.ff`
- Rahnamoun and van Duin, J. Phys. Chem. A, 2014, 118, 2780-2787
- DOI: 10.1021/jp4121029

Completed stages:

| Stage | Atoms | C | H | N | Polymer O | Incident AO O |
|---|---:|---:|---:|---:|---:|---:|
| Initial Kapton | 1872 | 1056 | 480 | 96 | 240 | 0 |
| Relaxed amorphous Kapton | 1872 | 1056 | 480 | 96 | 240 | 0 |
| After AO bombardment | 2280 | 1019 | 444 | 93 | 227 | 497 |

Main molecular-scale observations:

- Relaxed amorphous density: 0.9867 g/cm3.
- AO bombardment finished normally in 0:10:54 wall time.
- Polymer atoms retained after AO: 1783 of 1872.
- Polymer atom loss during AO bombardment: 89 atoms, about 4.75%.
- Incident AO atoms retained in final model: 497.
- ReaxFF bond-order snapshots written: 13.

LAMMPS evidence files:

- `kapton_amorphous_model/kapton_amorphous_relaxed.data`
- `kapton_amorphous_model/kapton_after_ao.data`
- `kapton_amorphous_model/kapton_after_ao.xyz`
- `kapton_amorphous_model/kapton_ao_bombard.lammpstrj`
- `kapton_amorphous_model/kapton_ao_bonds.reaxff`
- `kapton_amorphous_model/lammps_ao_summary.md`

## LS-DYNA AO/UV impact coupling

Representative impact condition:

- 200 um aluminum particle
- 10 km/s normal incidence

Coupling scan result:

| Case | Failed solids | Deleted nodes | First failure time (ms) |
|---|---:|---:|---:|
| Pristine | 0 | 0 | - |
| AO-only | 0 | 0 | - |
| UV-only | 0 | 0 | - |
| AO+UV additive | 4 | 1 | 4.4442e-05 |
| AO+UV coupled | 12 | 5 | 1.9746e-05 |

Coupling indicators:

- Single-factor expectation: 0 failed solid elements.
- Additive AO+UV control: 4 failed solid elements.
- Coupled AO+UV result: 12 failed solid elements.
- Extra failed solids over additive control: 8.
- Factorial interaction term: 12.

LS-DYNA evidence files:

- `lsdyna_kapton_coupling_effect/coupling_effect_summary.md`
- `lsdyna_kapton_coupling_effect/coupling_effect_summary.csv`
- `lsdyna_kapton_coupling_effect/coupling_failed_solids.svg`
- `lsdyna_kapton_coupling_effect/04_AO_UV_coupled/d3plot`

## Integrated conclusion

The LAMMPS ReaxFF simulation provides molecular-scale evidence that AO exposure
changes the Kapton surface chemistry and removes polymer atoms. The LS-DYNA
impact simulations then show that AO/UV-aged Kapton has a substantially stronger
microdebris damage response than pristine or single-factor aged Kapton. Together,
the two scales support the coupled-damage mechanism: AO chemical erosion and UV
embrittlement jointly amplify local impact failure.
