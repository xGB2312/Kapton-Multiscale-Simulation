# Kapton LAMMPS ReaxFF AO Summary

| Stage | Atoms | C | H | N | Polymer O | Incident AO O | z range (A) |
|---|---:|---:|---:|---:|---:|---:|---:|
| kapton_initial_reax.data | 1872 | 1056 | 480 | 96 | 240 | 0 | 0.03 to 36.06 |
| kapton_amorphous_relaxed.data | 1872 | 1056 | 480 | 96 | 240 | 0 | 2.35 to 33.70 |
| kapton_after_ao.data | 2280 | 1019 | 444 | 93 | 227 | 497 | 0.04 to 79.91 |

Smoke-test final temperature: 235853.51 K.
Anneal final density: 0.9867 g/cm3.
AO bombardment final atom count from thermo: 2280.

AO bookkeeping:

- Initial polymer atoms: 1872
- Final polymer atoms retained: 1783
- Incident AO atoms retained in the final model: 497
- Bond-order snapshots written: 13

Use `kapton_after_ao.data`, `kapton_after_ao.xyz`, and `kapton_ao_bonds.reaxff` as the molecular-scale evidence for AO chemical aging.
For UV coupling, use the AO-derived structure/property changes together with the LS-DYNA AO+UV coupling scan.
