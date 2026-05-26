# Kapton Density Calibration for SCI Manuscript

Current relaxed model density: 0.9867 g/cm3.

The current model is useful as a workflow proof, but it is too low for publication-level
Kapton property claims. These fixed-density cases test whether the same Kapton network can
remain numerically stable at densities closer to reported Kapton film density.

| Target density (g/cm3) | Cubic box length (A) | Folder |
|---:|---:|---|
| 1.100 | 30.258 | rho_1p1 |
| 1.250 | 28.996 | rho_1p25 |
| 1.350 | 28.262 | rho_1p35 |
| 1.420 | 27.789 | rho_1p42 |

Run in WSL:

```bash
cd /mnt/c/Users/92702/Documents/Codex/2026-05-12/new-chat/kapton_density_calibration
bash run_density_calibration_wsl.sh
```

If the 1.42 g/cm3 case is unstable, use the highest stable case between 1.25 and
1.42 g/cm3, report it transparently, and run at least three independent samples for
SCI submission.
