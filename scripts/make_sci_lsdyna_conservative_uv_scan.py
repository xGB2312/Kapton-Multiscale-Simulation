#!/usr/bin/env python3
"""Generate LS-DYNA scan using conservative literature-calibrated UV damage."""

from __future__ import annotations

import csv
from pathlib import Path

from make_lsdyna_kapton_erosion_scan import Case, generate_case


AO_SUMMARY = Path("kapton_sci_ao_only/sci_ao_only_summary.csv")
UV_LEVELS = Path("kapton_uv_calibration/uv_calibration_levels.csv")
OUT = Path("lsdyna_sci_conservative_uv_lambda_scan")
SOLVER = r"E:\lsdyna\ls-dyna_smp_d_R16.1_180-gd50332dbe5_winx64_ifort190_sse2_studentversion.exe"
LAMBDAS = [0.0, 5.0, 10.0, 15.0, 20.0]


def read_main_ao_damage() -> dict[str, float]:
    with AO_SUMMARY.open(newline="", encoding="utf-8") as f:
        rows = {row["case"]: row for row in csv.DictReader(f)}
    ao_loss = float(rows["rho1p25_main"]["polymer_atom_loss_percent"]) / 100.0
    return {
        "D_thickness": ao_loss,
        "D_modulus": 0.50 * ao_loss,
        "D_yield": 0.80 * ao_loss,
        "D_failure_strain": 0.25 * ao_loss,
    }


def read_conservative_uv_damage() -> dict[str, float]:
    with UV_LEVELS.open(newline="", encoding="utf-8-sig") as f:
        rows = {row["level"]: row for row in csv.DictReader(f)}
    row = rows["UV_literature_modulus_only"]
    return {
        "D_thickness": float(row["D_thickness"]),
        "D_modulus": float(row["D_modulus"]),
        "D_yield": float(row["D_yield"]),
        "D_failure_strain": float(row["D_failure_strain"]),
    }


def coupled(d_ao: float, d_uv: float, lam: float) -> float:
    return min(0.95, d_ao + d_uv + lam * d_ao * d_uv)


def properties_from_damage(d: dict[str, float]) -> tuple[float, float, float, float]:
    thickness = 0.200 * (1.0 - d["D_thickness"])
    modulus = 2.50 * (1.0 - d["D_modulus"])
    yield_gpa = 0.231 * (1.0 - d["D_yield"])
    failure = max(0.006, 0.080 * (1.0 - d["D_failure_strain"]))
    return thickness, modulus, yield_gpa, failure


def make_case(name: str, d: dict[str, float], note: str) -> Case:
    thickness, modulus, yield_gpa, failure = properties_from_damage(d)
    return Case(
        name=name,
        thickness_mm=thickness,
        modulus_gpa=modulus,
        yield_gpa=yield_gpa,
        tangent_gpa=max(0.001, 0.012 * modulus),
        failure_strain=failure,
        erosion_effeps=failure,
        erosion_mxeps=max(0.010, 1.5 * failure),
        note=note,
    )


def write_runner(cases: list[Case]) -> None:
    names = ", ".join(repr(case.name) for case in cases)
    body = [
        '$ErrorActionPreference = "Stop"',
        f'$solver = "{SOLVER}"',
        'if (!(Test-Path $solver)) { throw "LS-DYNA solver not found: $solver" }',
        f"$cases = @({names})",
        "foreach ($case in $cases) {",
        "    New-Item -ItemType Directory -Force -Path $case | Out-Null",
        '    Copy-Item "$case.key" "$case\\$case.key" -Force',
        "    Push-Location $case",
        '    & $solver i="$case.key" ncpu=2 memory=300m',
        "    Pop-Location",
        "}",
        'Write-Host "Done. Conservative UV lambda scan finished."',
    ]
    (OUT / "run_conservative_uv_lambda_scan_windows.ps1").write_text("\n".join(body) + "\n", encoding="ascii")


def write_summary_script() -> None:
    script = r'''#!/usr/bin/env python3
from __future__ import annotations
import csv
import re
from pathlib import Path

ROOT = Path("lsdyna_sci_conservative_uv_lambda_scan")
CASES = ["00_pristine", "01_AO_only", "02_UV_conservative", "03_AO_UV_lambda0", "04_AO_UV_lambda5", "05_AO_UV_lambda10", "06_AO_UV_lambda15", "07_AO_UV_lambda20"]
FLOAT = r"[-+]?(?:\d+\.\d*|\.\d+|\d+)(?:[Ee][-+]?\d+)?"

def failed_elements(text):
    ids = set(int(m.group(1)) for m in re.finditer(r"solid element\s+(\d+)\s+failed", text))
    times = [float(m.group(1)) for m in re.finditer(r"failed at time\s+(" + FLOAT + ")", text)]
    return len(ids), min(times) if times else None

def deleted_nodes(text):
    ids = set(int(m.group(1)) for m in re.finditer(r"node\s+number\s+(\d+)\s+deleted", text))
    return len(ids)

def lam(case):
    if "lambda0" in case: return 0.0
    m = re.search(r"lambda(\d+)", case)
    return float(m.group(1)) if m else None

rows = []
for case in CASES:
    text = (ROOT / case / "messag").read_text(errors="ignore") if (ROOT / case / "messag").exists() else ""
    fail, first = failed_elements(text)
    rows.append({
        "case": case,
        "lambda": lam(case),
        "status": "normal" if "N o r m a l    t e r m i n a t i o n" in text else "missing_or_check",
        "warnings": len(re.findall(r"\*\*\* Warning", text)),
        "failed_solid_elements": fail,
        "deleted_nodes": deleted_nodes(text),
        "first_failure_time_ms": first,
    })

csv_path = ROOT / "conservative_uv_lambda_scan_summary.csv"
with csv_path.open("w", newline="", encoding="utf-8-sig") as f:
    writer = csv.DictWriter(f, fieldnames=list(rows[0]))
    writer.writeheader()
    writer.writerows(rows)

md = ["# Conservative UV Lambda Scan Summary", "", "| Case | lambda | Status | Warnings | Failed solids | Deleted nodes | First failure time (ms) |", "|---|---:|---|---:|---:|---:|---:|"]
for row in rows:
    first = "" if row["first_failure_time_ms"] is None else f"{row['first_failure_time_ms']:.6g}"
    lam_text = "" if row["lambda"] is None else f"{row['lambda']:.1f}"
    md.append(f"| {row['case']} | {lam_text} | {row['status']} | {row['warnings']} | {row['failed_solid_elements']} | {row['deleted_nodes']} | {first} |")
failed = [row for row in rows if row["lambda"] is not None and row["failed_solid_elements"] > 0]
md += ["", "## Interpretation", ""]
if failed:
    first = min(failed, key=lambda row: row["lambda"])
    md.append(f"Under conservative UV calibration, first impact failure appears at lambda = {first['lambda']:.1f}.")
else:
    md.append("No coupled case failed under conservative UV calibration in this scan range.")
(ROOT / "conservative_uv_lambda_scan_summary.md").write_text("\n".join(md) + "\n", encoding="utf-8")
print(csv_path)
print(ROOT / "conservative_uv_lambda_scan_summary.md")
'''
    Path("summarize_sci_conservative_uv_lambda_scan.py").write_text(script, encoding="utf-8", newline="\n")


def write_readme(cases: list[Case]) -> None:
    rows = "\n".join(
        f"| `{case.name}` | {case.thickness_mm:.4f} | {case.modulus_gpa:.4f} | {case.yield_gpa:.4f} | {case.failure_strain:.4f} |"
        for case in cases
    )
    (OUT / "README.md").write_text(
        f"""# Conservative UV Lambda Scan

This scan uses the literature-anchored conservative UV level:

- `D_modulus,UV = 1 - 3.13 / 3.45 = 0.0928`
- mild calibrated strength/failure-strain losses
- no UV thickness loss

| Case | thickness (mm) | E (GPa) | yield (GPa) | failure strain |
|---|---:|---:|---:|---:|
{rows}

Run in Windows PowerShell:

```powershell
cd C:\\Users\\92702\\Documents\\Codex\\2026-05-12\\new-chat\\lsdyna_sci_conservative_uv_lambda_scan
powershell -ExecutionPolicy Bypass -File .\\run_conservative_uv_lambda_scan_windows.ps1
```

Then summarize:

```powershell
cd C:\\Users\\92702\\Documents\\Codex\\2026-05-12\\new-chat
& 'C:\\Users\\92702\\.cache\\codex-runtimes\\codex-primary-runtime\\dependencies\\python\\python.exe' summarize_sci_conservative_uv_lambda_scan.py
cat .\\lsdyna_sci_conservative_uv_lambda_scan\\conservative_uv_lambda_scan_summary.md
```
""",
        encoding="utf-8",
        newline="\n",
    )


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    ao = read_main_ao_damage()
    uv = read_conservative_uv_damage()
    cases = [
        Case("00_pristine", 0.200, 2.50, 0.231, 0.030, 0.080, 0.080, 0.120, "fresh Kapton"),
        make_case("01_AO_only", ao, "updated AO-only from density-calibrated ReaxFF"),
        make_case("02_UV_conservative", uv, "literature-anchored conservative UV-only"),
    ]
    for lam in LAMBDAS:
        d = {key: coupled(ao[key], uv[key], lam) for key in ao}
        suffix = str(lam).replace(".0", "").replace(".", "p")
        cases.append(make_case(f"0{len(cases)}_AO_UV_lambda{suffix}", d, f"conservative UV AO/UV coupling lambda={lam}"))

    for case in cases:
        generate_case(case, OUT / f"{case.name}.key", speed_km_s=10.0)
    write_runner(cases)
    write_summary_script()
    write_readme(cases)
    print(f"Wrote {len(cases)} conservative UV LS-DYNA cases to {OUT}")


if __name__ == "__main__":
    main()
