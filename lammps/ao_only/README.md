# SCI AO-only Rerun Cases

Purpose: rerun AO-only exposure using density-calibrated Kapton models.

Main model:

- `rho1p25_main`: lowest residual pressure after density calibration. Use as the main SCI baseline.

Sensitivity model:

- `rho1p35_sensitivity`: higher density comparison. Use to show whether AO damage trend depends on density.

Run in WSL:

```bash
cd /mnt/c/Users/92702/Documents/Codex/2026-05-12/new-chat/kapton_sci_ao_only
bash run_sci_ao_only_wsl.sh
```

For a cautious speed-up, try:

```bash
NP=2 bash run_sci_ao_only_wsl.sh
```

After completion:

```bash
cat sci_ao_only_summary.md
```
