#!/usr/bin/env python3
"""Generate LS-DYNA impact cases from the updated SCI AO/UV matrix."""

from __future__ import annotations

import csv
from pathlib import Path

from make_lsdyna_kapton_erosion_scan import Case, generate_case


MATRIX = Path("kapton_sci_ao_uv_matrix/sci_ao_uv_matrix_from_updated_ao.csv")
OUT = Path("lsdyna_sci_ao_uv_lambda_scan")
SOLVER = r"E:\lsdyna\ls-dyna_smp_d_R16.1_180-gd50332dbe5_winx64_ifort190_sse2_studentversion.exe"


SELECTED = {
    "rho1p25_main__AO_only": "01_AO_only_updated",
    "rho1p25_main__UV_only": "02_UV_only_calibrated",
    "rho1p25_main__AO_UV_lambda_0p0": "03_AO_UV_additive_lambda0",
    "rho1p25_main__AO_UV_lambda_2p5": "04_AO_UV_lambda2p5",
    "rho1p25_main__AO_UV_lambda_5p0": "05_AO_UV_lambda5p0",
    "rho1p25_main__AO_UV_lambda_10p0": "06_AO_UV_lambda10p0",
}


def read_matrix() -> dict[str, dict[str, str]]:
    with MATRIX.open(newline="", encoding="utf-8-sig") as f:
        return {row["case"]: row for row in csv.DictReader(f)}


def case_from_row(name: str, row: dict[str, str], note: str) -> Case:
    modulus = float(row["modulus_gpa"])
    failure = max(0.006, float(row["failure_strain"]))
    return Case(
        name=name,
        thickness_mm=float(row["thickness_mm"]),
        modulus_gpa=modulus,
        yield_gpa=float(row["yield_gpa"]),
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
        'Write-Host "Done. SCI AO/UV lambda scan finished."',
    ]
    (OUT / "run_sci_ao_uv_lambda_scan_windows.ps1").write_text("\n".join(body) + "\n", encoding="ascii")


def write_readme(cases: list[Case]) -> None:
    rows = "\n".join(
        f"| `{case.name}` | {case.thickness_mm:.4f} | {case.modulus_gpa:.4f} | {case.yield_gpa:.4f} | {case.failure_strain:.4f} |"
        for case in cases
    )
    (OUT / "README.md").write_text(
        f"""# SCI AO/UV LS-DYNA Lambda Scan

These impact cases use the updated density-calibrated AO-only result as the AO damage source.

| Case | thickness (mm) | E (GPa) | yield (GPa) | failure strain |
|---|---:|---:|---:|---:|
{rows}

Run in Windows PowerShell:

```powershell
cd C:\\Users\\92702\\Documents\\Codex\\2026-05-12\\new-chat\\lsdyna_sci_ao_uv_lambda_scan
.\\run_sci_ao_uv_lambda_scan_windows.ps1
```

After running, the existing LS-DYNA summary workflow can be adapted to parse `messag` and `glstat`.
The key comparison is whether failed elements increase monotonically from lambda = 0 to lambda = 10.
""",
        encoding="utf-8",
        newline="\n",
    )


def main() -> None:
    matrix = read_matrix()
    OUT.mkdir(parents=True, exist_ok=True)

    cases = [
        Case("00_pristine", 0.200, 2.50, 0.231, 0.030, 0.080, 0.080, 0.120, "fresh Kapton baseline")
    ]
    for source_name, out_name in SELECTED.items():
        row = matrix[source_name]
        lam = row["lambda"] or "NA"
        cases.append(case_from_row(out_name, row, f"updated AO/UV matrix source={source_name}, lambda={lam}"))

    for case in cases:
        generate_case(case, OUT / f"{case.name}.key", speed_km_s=10.0)
    write_runner(cases)
    write_readme(cases)
    print(f"Wrote {len(cases)} LS-DYNA cases to {OUT}")


if __name__ == "__main__":
    main()
