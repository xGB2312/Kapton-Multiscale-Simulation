# AO-only Thermal Boundary Sensitivity

Purpose: check whether the AO-only erosion trend is an artifact of heat accumulation in the small MD cell.

Cases:

| Case | Meaning |
|---|---|
| `01_baseline_short` | same boundary style as the main AO-only run, shorter exposure |
| `02_bottom_heat_sink` | stronger bottom heat-sink layer |
| `03_low_flux` | lower AO injection flux, same AO count as short cases |

Run in WSL:

```bash
cd /mnt/c/Users/92702/Documents/Codex/2026-05-12/new-chat/kapton_sci_ao_thermal_sensitivity
bash run_ao_thermal_sensitivity_wsl.sh
```

Optional speed-up:

```bash
NP=2 bash run_ao_thermal_sensitivity_wsl.sh
```

After completion:

```bash
cat ao_thermal_sensitivity_summary.md
```
