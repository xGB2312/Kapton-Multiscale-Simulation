# Conservative UV Lambda Scan

This scan uses the literature-anchored conservative UV level:

- `D_modulus,UV = 1 - 3.13 / 3.45 = 0.0928`
- mild calibrated strength/failure-strain losses
- no UV thickness loss

| Case | thickness (mm) | E (GPa) | yield (GPa) | failure strain |
|---|---:|---:|---:|---:|
| `00_pristine` | 0.2000 | 2.5000 | 0.2310 | 0.0800 |
| `01_AO_only` | 0.1890 | 2.4312 | 0.2208 | 0.0789 |
| `02_UV_conservative` | 0.2000 | 2.2681 | 0.2079 | 0.0680 |
| `03_AO_UV_lambda0` | 0.1890 | 2.1993 | 0.1977 | 0.0669 |
| `04_AO_UV_lambda5` | 0.1890 | 2.1674 | 0.1926 | 0.0661 |
| `05_AO_UV_lambda10` | 0.1890 | 2.1355 | 0.1876 | 0.0652 |
| `06_AO_UV_lambda15` | 0.1890 | 2.1036 | 0.1825 | 0.0644 |
| `07_AO_UV_lambda20` | 0.1890 | 2.0718 | 0.1774 | 0.0636 |

Run in Windows PowerShell:

```powershell
cd C:\Users\92702\Documents\Codex\2026-05-12\new-chat\lsdyna_sci_conservative_uv_lambda_scan
powershell -ExecutionPolicy Bypass -File .\run_conservative_uv_lambda_scan_windows.ps1
```

Then summarize:

```powershell
cd C:\Users\92702\Documents\Codex\2026-05-12\new-chat
& 'C:\Users\92702\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe' summarize_sci_conservative_uv_lambda_scan.py
cat .\lsdyna_sci_conservative_uv_lambda_scan\conservative_uv_lambda_scan_summary.md
```
