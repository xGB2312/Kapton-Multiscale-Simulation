# SCI AO/UV LS-DYNA Lambda Scan

These impact cases use the updated density-calibrated AO-only result as the AO damage source.

| Case | thickness (mm) | E (GPa) | yield (GPa) | failure strain |
|---|---:|---:|---:|---:|
| `00_pristine` | 0.2000 | 2.5000 | 0.2310 | 0.0800 |
| `01_AO_only_updated` | 0.1890 | 2.4312 | 0.2208 | 0.0789 |
| `02_UV_only_calibrated` | 0.2000 | 2.0800 | 0.1751 | 0.0600 |
| `03_AO_UV_additive_lambda0` | 0.1890 | 2.0112 | 0.1649 | 0.0589 |
| `04_AO_UV_lambda2p5` | 0.1890 | 1.9823 | 0.1588 | 0.0582 |
| `05_AO_UV_lambda5p0` | 0.1890 | 1.9535 | 0.1526 | 0.0575 |
| `06_AO_UV_lambda10p0` | 0.1890 | 1.8957 | 0.1403 | 0.0561 |

Run in Windows PowerShell:

```powershell
cd C:\Users\92702\Documents\Codex\2026-05-12\new-chat\lsdyna_sci_ao_uv_lambda_scan
.\run_sci_ao_uv_lambda_scan_windows.ps1
```

After running, the existing LS-DYNA summary workflow can be adapted to parse `messag` and `glstat`.
The key comparison is whether failed elements increase monotonically from lambda = 0 to lambda = 10.
