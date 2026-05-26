#!/usr/bin/env python3
"""Generate refined LS-DYNA cases for AO/UV coupling lambda threshold."""

from __future__ import annotations

import csv
from pathlib import Path

from make_lsdyna_kapton_erosion_scan import Case, generate_case


MATRIX = Path("kapton_sci_ao_uv_matrix/sci_ao_uv_matrix_from_updated_ao.csv")
OUT = Path("lsdyna_sci_ao_uv_lambda_refinement")
SOLVER = r"E:\lsdyna\ls-dyna_smp_d_R16.1_180-gd50332dbe5_winx64_ifort190_sse2_studentversion.exe"
LAMBDAS = [6.0, 7.0, 8.0, 9.0]


def read_base_damage() -> tuple[dict[str, float], dict[str, float]]:
    with MATRIX.open(newline="", encoding="utf-8-sig") as f:
        rows = {row["case"]: row for row in csv.DictReader(f)}
    ao = rows["rho1p25_main__AO_only"]
    uv = rows["rho1p25_main__UV_only"]
    keys = ["D_thickness", "D_modulus", "D_yield", "D_failure_strain"]
    return ({k: float(ao[k]) for k in keys}, {k: float(uv[k]) for k in keys})


def coupled(d_ao: float, d_uv: float, lam: float) -> float:
    return min(0.95, d_ao + d_uv + lam * d_ao * d_uv)


def make_case(lam: float, ao: dict[str, float], uv: dict[str, float]) -> Case:
    d = {k: coupled(ao[k], uv[k], lam) for k in ao}
    thickness = 0.200 * (1.0 - d["D_thickness"])
    modulus = 2.50 * (1.0 - d["D_modulus"])
    yield_gpa = 0.231 * (1.0 - d["D_yield"])
    failure = max(0.006, 0.080 * (1.0 - d["D_failure_strain"]))
    name = f"lambda_{str(lam).replace('.', 'p')}"
    return Case(
        name=name,
        thickness_mm=thickness,
        modulus_gpa=modulus,
        yield_gpa=yield_gpa,
        tangent_gpa=max(0.001, 0.012 * modulus),
        failure_strain=failure,
        erosion_effeps=failure,
        erosion_mxeps=max(0.010, 1.5 * failure),
        note=f"refined AO/UV coupling threshold lambda={lam}",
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
        'Write-Host "Done. Lambda refinement scan finished."',
    ]
    (OUT / "run_lambda_refinement_windows.ps1").write_text("\n".join(body) + "\n", encoding="ascii")


def write_readme(cases: list[Case]) -> None:
    rows = "\n".join(
        f"| `{case.name}` | {case.thickness_mm:.4f} | {case.modulus_gpa:.4f} | {case.yield_gpa:.4f} | {case.failure_strain:.4f} |"
        for case in cases
    )
    (OUT / "README.md").write_text(
        f"""# AO/UV Lambda Threshold Refinement

Purpose: refine the threshold between lambda = 5, where no failure occurred, and lambda = 10, where impact failure appeared.

| Case | thickness (mm) | E (GPa) | yield (GPa) | failure strain |
|---|---:|---:|---:|---:|
{rows}

Run in Windows PowerShell:

```powershell
cd C:\\Users\\92702\\Documents\\Codex\\2026-05-12\\new-chat\\lsdyna_sci_ao_uv_lambda_refinement
powershell -ExecutionPolicy Bypass -File .\\run_lambda_refinement_windows.ps1
```

Then summarize with:

```powershell
cd C:\\Users\\92702\\Documents\\Codex\\2026-05-12\\new-chat
& 'C:\\Users\\92702\\.cache\\codex-runtimes\\codex-primary-runtime\\dependencies\\python\\python.exe' summarize_sci_lsdyna_lambda_refinement.py
```
""",
        encoding="utf-8",
        newline="\n",
    )


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    ao, uv = read_base_damage()
    cases = [make_case(lam, ao, uv) for lam in LAMBDAS]
    for case in cases:
        generate_case(case, OUT / f"{case.name}.key", speed_km_s=10.0)
    write_runner(cases)
    write_readme(cases)
    print(f"Wrote {len(cases)} lambda refinement cases to {OUT}")


if __name__ == "__main__":
    main()
