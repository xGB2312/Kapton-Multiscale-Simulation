# AO/UV Lambda Threshold Refinement

Purpose: refine the threshold between lambda = 5, where no failure occurred, and lambda = 10, where impact failure appeared.

| Case | thickness (mm) | E (GPa) | yield (GPa) | failure strain |
|---|---:|---:|---:|---:|
| `lambda_6p0` | 0.1890 | 1.9419 | 0.1502 | 0.0572 |
| `lambda_7p0` | 0.1890 | 1.9303 | 0.1477 | 0.0570 |
| `lambda_8p0` | 0.1890 | 1.9188 | 0.1452 | 0.0567 |
| `lambda_9p0` | 0.1890 | 1.9072 | 0.1428 | 0.0564 |

Run in Windows PowerShell:

```powershell
cd C:\Users\92702\Documents\Codex\2026-05-12\new-chat\lsdyna_sci_ao_uv_lambda_refinement
powershell -ExecutionPolicy Bypass -File .\run_lambda_refinement_windows.ps1
```

Then summarize with:

```powershell
cd C:\Users\92702\Documents\Codex\2026-05-12\new-chat
& 'C:\Users\92702\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe' summarize_sci_lsdyna_lambda_refinement.py
```
