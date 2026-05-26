# SCI AO-only Results Note

The density-calibrated AO-only reruns finished for both the main and high-density sensitivity models.

| Case | Density role | Polymer atom loss | Loss (%) | Retained incident AO | Final temperature (K) |
|---|---|---:|---:|---:|---:|
| rho1p25_main | main baseline | 103 | 5.502 | 500 | 6473.5 |
| rho1p35_sensitivity | density sensitivity | 100 | 5.342 | 500 | 6672.9 |

Mean polymer atom loss across the two density-calibrated models is 5.422%.
The difference between the two density cases is 0.160 percentage points, indicating that
the AO erosion trend is not strongly affected by the selected calibrated density in this screening.

Important caveat: the final reported global temperatures exceed 6000 K. This is consistent with
strong hyperthermal energy input and limited heat dissipation in a short bombardment cell, but it
must be handled through a boundary-condition or thermal-control sensitivity test before a full SCI
submission.

Figures:

- `figure_sci_ao_loss.svg`
- `figure_sci_ao_temperature.svg`
