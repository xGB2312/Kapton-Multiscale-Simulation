#!/usr/bin/env python3
"""Prepare AO-only thermal/boundary sensitivity cases for SCI validation."""

from __future__ import annotations

import argparse
import shutil
from pathlib import Path


CASES = [
    {
        "name": "01_baseline_short",
        "description": "same boundary style as AO-only main run, reduced AO count",
        "ao_count": 200,
        "deposit_interval": 20,
        "run_steps": 6000,
        "bath": "mobile",
        "bath_damp": 100.0,
    },
    {
        "name": "02_bottom_heat_sink",
        "description": "bottom heat-sink layer thermostatted more strongly",
        "ao_count": 200,
        "deposit_interval": 20,
        "run_steps": 6000,
        "bath": "sink",
        "bath_damp": 25.0,
    },
    {
        "name": "03_low_flux",
        "description": "lower AO injection flux with longer interval",
        "ao_count": 200,
        "deposit_interval": 50,
        "run_steps": 12000,
        "bath": "mobile",
        "bath_damp": 100.0,
    },
]


def write_input(case_dir: Path, case: dict[str, object]) -> None:
    if case["bath"] == "sink":
        bath_block = f"""region          sink block EDGE EDGE EDGE EDGE 3.0 10.0 units box
group           sink region sink
fix             bath sink langevin 300.0 300.0 {case['bath_damp']} 238742 zero yes
"""
    else:
        bath_block = f"""fix             bath mobile langevin 300.0 300.0 {case['bath_damp']} 238742 zero yes
"""

    case_dir.joinpath("in.ao_thermal_sensitivity").write_text(
        f"""# AO-only thermal/boundary sensitivity: {case['name']}
# {case['description']}

units           real
atom_style      charge
boundary        p p f
read_data       kapton_start.data extra/atom/types 1
mass            5 15.999

change_box      all z final 0.0 85.0 boundary p p f units box

pair_style      reaxff NULL
pair_coeff      * * ffield.reax C H N O O
fix             qeq all qeq/reaxff 1 0.0 10.0 1.0e-6 reaxff

neighbor        2.0 bin
neigh_modify    every 10 delay 0 check yes

region          lower block EDGE EDGE EDGE EDGE EDGE 3.0 units box
group           lower region lower
group           mobile subtract all lower
group           polymer type 1 2 3 4
compute         tpoly polymer temp
compute_modify  tpoly dynamic/dof yes

velocity        mobile create 300.0 83475 mom yes rot yes dist gaussian
fix             hold lower setforce 0.0 0.0 0.0
fix             int all nve
{bath_block}
region          inject block EDGE EDGE EDGE EDGE 62.0 80.0 units box
fix             ao all deposit {case['ao_count']} 5 {case['deposit_interval']} 92345 region inject near 1.5 &
                vx -0.003 0.003 vy -0.003 0.003 vz -0.080 -0.068 units box

timestep        0.1
thermo          500
thermo_style    custom step atoms temp c_tpoly pe etotal press
thermo_modify   lost ignore

dump            traj all custom 1000 ao_thermal_sensitivity.lammpstrj id type q x y z
dump_modify     traj element C H N O O
fix             bonds all reaxff/bonds 1000 ao_thermal_sensitivity_bonds.reaxff

run             {case['run_steps']}

write_data      after_ao_thermal_sensitivity.data
write_dump      all custom after_ao_thermal_sensitivity.xyz id type q x y z
""",
        encoding="utf-8",
        newline="\n",
    )


def write_runner(out: Path, lammps_bin: str) -> None:
    case_names = " ".join(case["name"] for case in CASES)
    out.joinpath("run_ao_thermal_sensitivity_wsl.sh").write_text(
        f"""#!/usr/bin/env bash
set -euo pipefail

LMP="${{LMP:-{lammps_bin}}}"
NP="${{NP:-1}}"

cd "$(dirname "$0")"

run_lammps() {{
  local input="$1"
  if [[ "$NP" -gt 1 ]] && command -v mpirun >/dev/null 2>&1; then
    mpirun -np "$NP" "$LMP" -in "$input"
  else
    "$LMP" -in "$input"
  fi
}}

for case_dir in {case_names}; do
  echo "===== Running $case_dir ====="
  (
    cd "$case_dir"
    run_lammps in.ao_thermal_sensitivity | tee log.ao_thermal_sensitivity
  )
done

python3 summarize_ao_thermal_sensitivity.py
""",
        encoding="utf-8",
        newline="\n",
    )


def write_summarizer(out: Path) -> None:
    out.joinpath("summarize_ao_thermal_sensitivity.py").write_text(
        """#!/usr/bin/env python3
from pathlib import Path
import csv
import re

CASES = ["01_baseline_short", "02_bottom_heat_sink", "03_low_flux"]

def parse_counts(path):
    if not path.exists():
        return None
    counts = {}
    atoms_declared = None
    in_atoms = False
    for raw in path.read_text(errors="replace").splitlines():
        line = raw.strip()
        if not line:
            continue
        fields = line.split()
        if len(fields) >= 2 and fields[1] == "atoms":
            atoms_declared = int(fields[0])
        if line.startswith("Atoms"):
            in_atoms = True
            continue
        if in_atoms and line[0].isalpha() and not line[0].isdigit():
            break
        if in_atoms and len(fields) >= 2:
            try:
                typ = int(fields[1])
            except ValueError:
                continue
            counts[typ] = counts.get(typ, 0) + 1
    return atoms_declared, counts

def thermo(path):
    header = None
    last = None
    max_all = None
    max_poly = None
    had_error = False
    if not path.exists():
        return {}
    for raw in path.read_text(errors="replace").splitlines():
        if "ERROR" in raw or "Lost atoms" in raw or "Segmentation" in raw:
            had_error = True
        fields = raw.split()
        if fields[:2] == ["Step", "Atoms"]:
            header = fields
            continue
        if header and fields and re.match(r"^-?\\d+$", fields[0]) and len(fields) == len(header):
            row = dict(zip(header, fields))
            last = row
            try:
                max_all = max(float(row["Temp"]), max_all if max_all is not None else float(row["Temp"]))
                max_poly = max(float(row["c_tpoly"]), max_poly if max_poly is not None else float(row["c_tpoly"]))
            except (KeyError, ValueError):
                pass
    out = last or {}
    out["max_all_temp_K"] = max_all if max_all is not None else ""
    out["max_polymer_temp_K"] = max_poly if max_poly is not None else ""
    out["had_error"] = had_error
    return out

rows = []
for case in CASES:
    case_dir = Path(case)
    start = parse_counts(case_dir / "kapton_start.data")
    after = parse_counts(case_dir / "after_ao_thermal_sensitivity.data")
    th = thermo(case_dir / "log.ao_thermal_sensitivity")
    if start and after:
        polymer_start = sum(start[1].get(i, 0) for i in [1, 2, 3, 4])
        polymer_after = sum(after[1].get(i, 0) for i in [1, 2, 3, 4])
        loss = polymer_start - polymer_after
        loss_pct = 100.0 * loss / polymer_start
        retained_ao = after[1].get(5, 0)
    else:
        polymer_start = polymer_after = loss = loss_pct = retained_ao = ""
    rows.append({
        "case": case,
        "status": "finished" if after else "missing",
        "had_error": th.get("had_error", ""),
        "polymer_atom_loss": loss,
        "polymer_atom_loss_percent": loss_pct,
        "retained_incident_ao": retained_ao,
        "final_atoms": after[0] if after else "",
        "final_all_temp_K": th.get("Temp", ""),
        "final_polymer_temp_K": th.get("c_tpoly", ""),
        "max_all_temp_K": th.get("max_all_temp_K", ""),
        "max_polymer_temp_K": th.get("max_polymer_temp_K", ""),
        "final_step": th.get("Step", ""),
    })

with open("ao_thermal_sensitivity_summary.csv", "w", newline="", encoding="utf-8") as f:
    writer = csv.DictWriter(f, fieldnames=list(rows[0]))
    writer.writeheader()
    writer.writerows(rows)

with open("ao_thermal_sensitivity_summary.md", "w", encoding="utf-8") as f:
    f.write("# AO-only Thermal Boundary Sensitivity Summary\\n\\n")
    f.write("| Case | Status | Loss (%) | Retained AO | Final all T (K) | Final polymer T (K) | Max polymer T (K) |\\n")
    f.write("|---|---:|---:|---:|---:|---:|---:|\\n")
    for row in rows:
        loss = row["polymer_atom_loss_percent"]
        loss_text = f"{loss:.3f}" if isinstance(loss, float) else ""
        f.write(
            f"| {row['case']} | {row['status']} | {loss_text} | {row['retained_incident_ao']} | "
            f"{row['final_all_temp_K']} | {row['final_polymer_temp_K']} | {row['max_polymer_temp_K']} |\\n"
        )
print("Wrote ao_thermal_sensitivity_summary.md and ao_thermal_sensitivity_summary.csv")
""",
        encoding="utf-8",
        newline="\n",
    )


def write_readme(out: Path) -> None:
    out.joinpath("README.md").write_text(
        """# AO-only Thermal Boundary Sensitivity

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
""",
        encoding="utf-8",
        newline="\n",
    )


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", type=Path, default=Path("kapton_sci_ao_thermal_sensitivity"))
    parser.add_argument("--source", type=Path, default=Path("kapton_sci_ao_only/rho1p25_main/kapton_start.data"))
    parser.add_argument("--ffield", type=Path, default=Path("kapton_amorphous_model/ffield.reax"))
    parser.add_argument("--lammps-bin", default="/home/hcczs/.local/bin/lmp")
    args = parser.parse_args()

    if not args.source.exists():
        raise FileNotFoundError(args.source)
    if not args.ffield.exists():
        raise FileNotFoundError(args.ffield)

    args.out.mkdir(parents=True, exist_ok=True)
    for case in CASES:
        case_dir = args.out / str(case["name"])
        case_dir.mkdir(parents=True, exist_ok=True)
        shutil.copy2(args.source, case_dir / "kapton_start.data")
        shutil.copy2(args.ffield, case_dir / "ffield.reax")
        write_input(case_dir, case)

    write_runner(args.out, args.lammps_bin)
    write_summarizer(args.out)
    write_readme(args.out)
    print(f"Wrote AO thermal sensitivity cases to {args.out}")


if __name__ == "__main__":
    main()
