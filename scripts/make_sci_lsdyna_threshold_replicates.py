#!/usr/bin/env python3
"""Generate LS-DYNA replicate cases near the AO/UV lambda threshold."""

from __future__ import annotations

import math
from dataclasses import dataclass
from pathlib import Path


OUT = Path("lsdyna_sci_lambda_threshold_replicates")
SOLVER = r"E:\lsdyna\ls-dyna_smp_d_R16.1_180-gd50332dbe5_winx64_ifort190_sse2_studentversion.exe"


@dataclass(frozen=True)
class RepCase:
    name: str
    lam: float
    thickness_mm: float
    modulus_gpa: float
    yield_gpa: float
    failure_strain: float
    offset_x: float
    offset_y: float


REPLICATES = [
    (0.000, 0.000),
    (0.035, 0.000),
    (0.000, 0.035),
]


def fmt(vals):
    return ",".join(str(v) for v in vals) + "\n"


def coupled(d_ao: float, d_uv: float, lam: float) -> float:
    return min(0.95, d_ao + d_uv + lam * d_ao * d_uv)


def damage_for_lambda(lam: float) -> dict[str, float]:
    ao = {
        "D_thickness": 0.0550213675,
        "D_modulus": 0.0275106838,
        "D_yield": 0.0440170940,
        "D_failure_strain": 0.0137553419,
    }
    uv = {
        "D_thickness": 0.0,
        "D_modulus": 0.168,
        "D_yield": 0.242,
        "D_failure_strain": 0.250,
    }
    return {key: coupled(ao[key], uv[key], lam) for key in ao}


def make_case(lam: float, rep: int, offset_x: float, offset_y: float) -> RepCase:
    d = damage_for_lambda(lam)
    return RepCase(
        name=f"lambda_{str(lam).replace('.', 'p')}_rep{rep}",
        lam=lam,
        thickness_mm=0.200 * (1.0 - d["D_thickness"]),
        modulus_gpa=2.50 * (1.0 - d["D_modulus"]),
        yield_gpa=0.231 * (1.0 - d["D_yield"]),
        failure_strain=max(0.006, 0.080 * (1.0 - d["D_failure_strain"])),
        offset_x=offset_x,
        offset_y=offset_y,
    )


def add_node(nodes, node_index, xyz):
    key = tuple(round(v, 9) for v in xyz)
    if key not in node_index:
        node_index[key] = len(nodes) + 1
        nodes.append((node_index[key], *xyz))
    return node_index[key]


def generate_case(case: RepCase, path: Path, speed_km_s: float = 10.0) -> None:
    plate_l = 4.0
    nx = ny = 20
    nz = 2
    radius = 0.10
    sphere_div = 6
    projectile_z0 = case.thickness_mm + 0.16
    velocity = -speed_km_s * 1000.0
    tangent_gpa = max(0.001, 0.012 * case.modulus_gpa)
    erosion_effeps = case.failure_strain
    erosion_mxeps = max(0.010, 1.5 * case.failure_strain)

    nodes = []
    node_index = {}
    elems = []
    plate_node_ids = set()
    projectile_node_ids = set()

    for k in range(nz + 1):
        z = k * case.thickness_mm / nz
        for j in range(ny + 1):
            y = -plate_l / 2 + j * plate_l / ny
            for i in range(nx + 1):
                x = -plate_l / 2 + i * plate_l / nx
                plate_node_ids.add(add_node(nodes, node_index, (x, y, z)))

    eid = 1

    def pid(i, j, k):
        x = -plate_l / 2 + i * plate_l / nx
        y = -plate_l / 2 + j * plate_l / ny
        z = k * case.thickness_mm / nz
        return node_index[(round(x, 9), round(y, 9), round(z, 9))]

    for k in range(nz):
        for j in range(ny):
            for i in range(nx):
                elems.append((
                    eid, 1,
                    pid(i, j, k), pid(i + 1, j, k), pid(i + 1, j + 1, k), pid(i, j + 1, k),
                    pid(i, j, k + 1), pid(i + 1, j, k + 1), pid(i + 1, j + 1, k + 1), pid(i, j + 1, k + 1),
                ))
                eid += 1

    h = 2.0 * radius / sphere_div
    start = -radius
    for ix in range(sphere_div):
        for iy in range(sphere_div):
            for iz in range(sphere_div):
                cx = start + (ix + 0.5) * h
                cy = start + (iy + 0.5) * h
                cz = start + (iz + 0.5) * h
                if math.sqrt(cx * cx + cy * cy + cz * cz) > radius:
                    continue
                corners = [
                    (case.offset_x + start + ix * h, case.offset_y + start + iy * h, projectile_z0 + start + iz * h),
                    (case.offset_x + start + (ix + 1) * h, case.offset_y + start + iy * h, projectile_z0 + start + iz * h),
                    (case.offset_x + start + (ix + 1) * h, case.offset_y + start + (iy + 1) * h, projectile_z0 + start + iz * h),
                    (case.offset_x + start + ix * h, case.offset_y + start + (iy + 1) * h, projectile_z0 + start + iz * h),
                    (case.offset_x + start + ix * h, case.offset_y + start + iy * h, projectile_z0 + start + (iz + 1) * h),
                    (case.offset_x + start + (ix + 1) * h, case.offset_y + start + iy * h, projectile_z0 + start + (iz + 1) * h),
                    (case.offset_x + start + (ix + 1) * h, case.offset_y + start + (iy + 1) * h, projectile_z0 + start + (iz + 1) * h),
                    (case.offset_x + start + ix * h, case.offset_y + start + (iy + 1) * h, projectile_z0 + start + (iz + 1) * h),
                ]
                ids = [add_node(nodes, node_index, c) for c in corners]
                projectile_node_ids.update(ids)
                elems.append((eid, 2, *ids))
                eid += 1

    center_node = min(
        (n for n in nodes if n[0] in plate_node_ids),
        key=lambda item: item[1] * item[1] + item[2] * item[2] + (item[3] - case.thickness_mm) ** 2,
    )[0]

    with path.open("w", encoding="ascii") as f:
        f.write("*KEYWORD\n")
        f.write("*TITLE\n")
        f.write(f"Kapton threshold replicate: {case.name}\n")
        f.write("*CONTROL_TERMINATION\n")
        f.write(fmt(["0.00045", "0", "0.0", "0.0", "0.0", "0"]))
        f.write("*CONTROL_TIMESTEP\n")
        f.write(fmt(["0.0", "0.67", "0", "0.0", "0.0", "0", "1", "0"]))
        f.write("*CONTROL_HOURGLASS\n")
        f.write(fmt(["1", "0.03"]))
        f.write("*DATABASE_BINARY_D3PLOT\n")
        f.write(fmt(["0.000025", "0", "0", "0", "0"]))
        f.write("*DATABASE_GLSTAT\n")
        f.write(fmt(["0.00001"]))
        f.write("*DATABASE_MATSUM\n")
        f.write(fmt(["0.00001"]))
        f.write("*DATABASE_NODOUT\n")
        f.write(fmt(["0.00001"]))
        f.write("*DATABASE_HISTORY_NODE\n")
        f.write(fmt([center_node] + sorted(projectile_node_ids)[:7]))
        f.write("*SECTION_SOLID\n")
        f.write(fmt(["1", "1"]))
        f.write(fmt(["2", "1"]))
        f.write("*MAT_PIECEWISE_LINEAR_PLASTICITY\n")
        f.write(fmt(["1", "1.42e-6", f"{case.modulus_gpa:.5f}", "0.34", f"{case.yield_gpa:.5f}", f"{tangent_gpa:.5f}", f"{case.failure_strain:.5f}", "0.0"]))
        f.write(fmt(["0.0", "0.0", "0", "0", "0.0"]))
        f.write(fmt(["0.0", "0.0", "0.0", "0.0", "0.0", "0.0", "0.0", "0.0"]))
        f.write(fmt(["0.0", "0.0", "0.0", "0.0", "0.0", "0.0", "0.0", "0.0"]))
        f.write("*MAT_PIECEWISE_LINEAR_PLASTICITY\n")
        f.write(fmt(["2", "2.70e-6", "70.0", "0.33", "0.276", "0.69", "1.0", "0.0"]))
        f.write(fmt(["0.0", "0.0", "0", "0", "0.0"]))
        f.write(fmt(["0.0", "0.0", "0.0", "0.0", "0.0", "0.0", "0.0", "0.0"]))
        f.write(fmt(["0.0", "0.0", "0.0", "0.0", "0.0", "0.0", "0.0", "0.0"]))
        f.write("*MAT_ADD_EROSION\n")
        f.write(fmt(["1", "0", "0.0", "0.0", f"{erosion_effeps:.5f}", "0.0", "1", "1"]))
        f.write(fmt(["0.0", "0.0", "0.0", f"{erosion_mxeps:.5f}", "0.0", "0.0", "0.0", "0.0"]))
        f.write("*PART\nKapton plate\n")
        f.write(fmt(["1", "1", "1", "0", "0", "0", "0", "0"]))
        f.write("*PART\nAl near-sphere debris\n")
        f.write(fmt(["2", "2", "2", "0", "0", "0", "0", "0"]))
        f.write("*SET_PART_LIST\n")
        f.write(fmt(["100", "0", "0", "0", "0"]))
        f.write(fmt(["1"]))
        f.write("*SET_PART_LIST\n")
        f.write(fmt(["200", "0", "0", "0", "0"]))
        f.write(fmt(["2"]))
        f.write("*CONTACT_AUTOMATIC_SURFACE_TO_SURFACE\n")
        f.write(fmt(["200", "100", "2", "2", "0", "0", "0", "0"]))
        f.write(fmt(["0.05", "0.0", "0.0", "0.0", "20.0", "0", "0.0", "1.0e20"]))
        f.write(fmt(["1.0", "1.0", "0.0", "0.0", "1.0", "1.0", "1.0", "1.0"]))
        f.write(fmt(["0", "0.0", "0", "0", "0.0", "2", "0", "0"]))
        f.write(fmt(["0.0", "0", "0", "0", "0", "0", "0", "0"]))
        f.write("*BOUNDARY_SPC_NODE\n")
        for nid, x, y, z in nodes:
            if nid in plate_node_ids and abs(z) < 1e-9 and (abs(x) > 1.8 or abs(y) > 1.8):
                f.write(fmt([nid, "0", "1", "1", "1", "1", "1", "1"]))
        f.write("*INITIAL_VELOCITY_NODE\n")
        for nid in sorted(projectile_node_ids):
            f.write(fmt([nid, "0.0", "0.0", f"{velocity:.1f}", "0.0", "0.0", "0.0"]))
        f.write("*NODE\n")
        for node in nodes:
            f.write(fmt([node[0], f"{node[1]:.7f}", f"{node[2]:.7f}", f"{node[3]:.7f}", "0", "0"]))
        f.write("*ELEMENT_SOLID\n")
        for elem in elems:
            f.write(fmt(elem))
        f.write("*END\n")


def write_runner(cases: list[RepCase]) -> None:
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
        '    if ((Test-Path "messag") -and (Select-String -Path "messag" -Pattern "N o r m a l    t e r m i n a t i o n" -Quiet)) {',
        '        Write-Host "Skipping completed $case"',
        "        Pop-Location",
        "        continue",
        "    }",
        '    foreach ($old in @("d3*", "glstat", "matsum", "nodout", "messag", "status.out", "adptmp", "dyna.lsda", "group_file", "ldcrvv")) {',
        '        Remove-Item -Force -ErrorAction SilentlyContinue $old',
        '    }',
        '    & $solver i="$case.key" ncpu=2 memory=300m',
        "    Pop-Location",
        "}",
        'Write-Host "Done. Lambda threshold replicates finished."',
    ]
    (OUT / "run_threshold_replicates_windows.ps1").write_text("\n".join(body) + "\n", encoding="ascii")


def write_summarizer() -> None:
    script = r'''#!/usr/bin/env python3
from __future__ import annotations
import csv
import re
import statistics as st
from pathlib import Path

ROOT = Path("lsdyna_sci_lambda_threshold_replicates")
CASES = sorted([p.name for p in ROOT.glob("lambda_*_rep*") if p.is_dir()] or [p.stem for p in ROOT.glob("lambda_*_rep*.key")])
FLOAT = r"[-+]?(?:\d+\.\d*|\.\d+|\d+)(?:[Ee][-+]?\d+)?"

def lam(case):
    m = re.search(r"lambda_(\d+)p(\d+)_rep(\d+)", case)
    return float(f"{m.group(1)}.{m.group(2)}"), int(m.group(3))

def failed_elements(text):
    ids = set(int(m.group(1)) for m in re.finditer(r"solid element\s+(\d+)\s+failed", text))
    times = [float(m.group(1)) for m in re.finditer(r"failed at time\s+(" + FLOAT + ")", text)]
    return len(ids), min(times) if times else None

def deleted_nodes(text):
    ids = set(int(m.group(1)) for m in re.finditer(r"node\s+number\s+(\d+)\s+deleted", text))
    return len(ids)

rows = []
for case in CASES:
    text = (ROOT / case / "messag").read_text(errors="ignore") if (ROOT / case / "messag").exists() else ""
    lmb, rep = lam(case)
    fail, first = failed_elements(text)
    rows.append({
        "case": case,
        "lambda": lmb,
        "replicate": rep,
        "status": "normal" if "N o r m a l    t e r m i n a t i o n" in text else "missing_or_check",
        "warnings": len(re.findall(r"\*\*\* Warning", text)),
        "failed_solid_elements": fail,
        "deleted_nodes": deleted_nodes(text),
        "first_failure_time_ms": first,
    })

csv_path = ROOT / "threshold_replicates_summary.csv"
with csv_path.open("w", newline="", encoding="utf-8-sig") as f:
    writer = csv.DictWriter(f, fieldnames=list(rows[0]))
    writer.writeheader()
    writer.writerows(rows)

groups = {}
for row in rows:
    groups.setdefault(row["lambda"], []).append(row)

md = ["# Lambda Threshold Replicates Summary", "", "| lambda | n | failed reps | failed solids mean | failed solids sd | deleted nodes mean |", "|---:|---:|---:|---:|---:|---:|"]
for lmb in sorted(groups):
    vals = [r["failed_solid_elements"] for r in groups[lmb]]
    dels = [r["deleted_nodes"] for r in groups[lmb]]
    failed_reps = sum(1 for v in vals if v > 0)
    sd = st.stdev(vals) if len(vals) > 1 else 0.0
    md.append(f"| {lmb:.1f} | {len(vals)} | {failed_reps} | {st.mean(vals):.3f} | {sd:.3f} | {st.mean(dels):.3f} |")
md += ["", "## Raw Replicates", "", "| Case | lambda | rep | status | warnings | failed solids | deleted nodes | first failure time (ms) |", "|---|---:|---:|---|---:|---:|---:|---:|"]
for row in rows:
    first = "" if row["first_failure_time_ms"] is None else f"{row['first_failure_time_ms']:.6g}"
    md.append(f"| {row['case']} | {row['lambda']:.1f} | {row['replicate']} | {row['status']} | {row['warnings']} | {row['failed_solid_elements']} | {row['deleted_nodes']} | {first} |")
(ROOT / "threshold_replicates_summary.md").write_text("\n".join(md) + "\n", encoding="utf-8")
print(csv_path)
print(ROOT / "threshold_replicates_summary.md")
'''
    Path("summarize_sci_threshold_replicates.py").write_text(script, encoding="utf-8", newline="\n")


def write_readme(cases: list[RepCase]) -> None:
    rows = "\n".join(
        f"| `{case.name}` | {case.lam:.1f} | {case.offset_x:.3f} | {case.offset_y:.3f} | {case.failure_strain:.4f} |"
        for case in cases
    )
    (OUT / "README.md").write_text(
        f"""# Lambda Threshold Replicates

Purpose: test repeatability near the medium-UV lambda threshold.

| Case | lambda | impact x offset (mm) | impact y offset (mm) | failure strain |
|---|---:|---:|---:|---:|
{rows}

Run in Windows PowerShell:

```powershell
cd C:\\Users\\92702\\Documents\\Codex\\2026-05-12\\new-chat\\lsdyna_sci_lambda_threshold_replicates
powershell -ExecutionPolicy Bypass -File .\\run_threshold_replicates_windows.ps1
```

Summarize:

```powershell
cd C:\\Users\\92702\\Documents\\Codex\\2026-05-12\\new-chat
& 'C:\\Users\\92702\\.cache\\codex-runtimes\\codex-primary-runtime\\dependencies\\python\\python.exe' summarize_sci_threshold_replicates.py
cat .\\lsdyna_sci_lambda_threshold_replicates\\threshold_replicates_summary.md
```
""",
        encoding="utf-8",
        newline="\n",
    )


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    cases = []
    for lam in [0.0, 4.0, 5.0, 6.0, 7.0]:
        for rep, (ox, oy) in enumerate(REPLICATES, start=1):
            cases.append(make_case(lam, rep, ox, oy))
    for case in cases:
        generate_case(case, OUT / f"{case.name}.key")
    write_runner(cases)
    write_summarizer()
    write_readme(cases)
    print(f"Wrote {len(cases)} threshold replicate cases to {OUT}")


if __name__ == "__main__":
    main()
