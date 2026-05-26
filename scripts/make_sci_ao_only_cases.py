#!/usr/bin/env python3
"""Prepare SCI-grade AO-only rerun cases from density-calibrated Kapton models."""

from __future__ import annotations

import argparse
import shutil
from pathlib import Path


CASES = [
    ("rho1p25_main", "kapton_amorphous_model/kapton_sci_baseline_rho1p25.data"),
    ("rho1p35_sensitivity", "kapton_amorphous_model/kapton_sci_highdensity_rho1p35.data"),
]


def write_input(path: Path, source_label: str) -> None:
    path.write_text(
        f"""# SCI AO-only bombardment rerun: {source_label}
# Density-calibrated Kapton slab with incident atomic oxygen as separate type 5.

units           real
atom_style      charge
boundary        p p f
read_data       kapton_start.data extra/atom/types 1
mass            5 15.999

# Build a free-surface slab: keep Kapton coordinates unchanged and only add vacuum.
# Do not use remap here, otherwise the polymer slab is artificially stretched.
change_box      all z final 0.0 85.0 boundary p p f units box

pair_style      reaxff NULL
pair_coeff      * * ffield.reax C H N O O
fix             qeq all qeq/reaxff 1 0.0 10.0 1.0e-6 reaxff

neighbor        2.0 bin
neigh_modify    every 10 delay 0 check yes

region          lower block EDGE EDGE EDGE EDGE EDGE 3.0 units box
group           lower region lower
group           mobile subtract all lower

velocity        mobile create 300.0 73591 mom yes rot yes dist gaussian
fix             hold lower setforce 0.0 0.0 0.0
fix             int all nve
fix             bath mobile langevin 300.0 300.0 100.0 82341 zero yes

# 4.5 eV AO corresponds to about 7.4 km/s, approximately 0.074 A/fs.
region          inject block EDGE EDGE EDGE EDGE 62.0 80.0 units box
fix             ao all deposit 500 5 20 92345 region inject near 1.5 &
                vx -0.003 0.003 vy -0.003 0.003 vz -0.080 -0.068 units box

timestep        0.1
thermo          500
thermo_style    custom step atoms temp pe etotal press
thermo_modify   lost ignore

dump            traj all custom 1000 kapton_sci_ao.lammpstrj id type q x y z
dump_modify     traj element C H N O O
fix             bonds all reaxff/bonds 1000 kapton_sci_ao_bonds.reaxff

run             12000

write_data      kapton_sci_after_ao.data
write_dump      all custom kapton_sci_after_ao.xyz id type q x y z
""",
        encoding="utf-8",
        newline="\n",
    )


def write_runner(out: Path, lammps_bin: str) -> None:
    (out / "run_sci_ao_only_wsl.sh").write_text(
        f"""#!/usr/bin/env bash
set -euo pipefail

LMP="${{LMP:-{lammps_bin}}}"
NP="${{NP:-1}}"

cd "$(dirname "$0")"

if [[ ! -x "$LMP" ]]; then
  echo "LAMMPS executable not found or not executable: $LMP"
  exit 1
fi

run_lammps() {{
  local input="$1"
  if [[ "$NP" -gt 1 ]] && command -v mpirun >/dev/null 2>&1; then
    mpirun -np "$NP" "$LMP" -in "$input"
  else
    "$LMP" -in "$input"
  fi
}}

for case_dir in rho1p25_main rho1p35_sensitivity; do
  echo "===== Running $case_dir ====="
  (
    cd "$case_dir"
    run_lammps in.ao_only_sci | tee log.ao_only_sci
  )
done

python3 summarize_sci_ao_only.py
""",
        encoding="utf-8",
        newline="\n",
    )


def write_summary_script(out: Path) -> None:
    (out / "summarize_sci_ao_only.py").write_text(
        """#!/usr/bin/env python3
from pathlib import Path
import csv
import re

def parse_counts(data_path):
    if not data_path.exists():
        return None
    counts = {}
    in_atoms = False
    atoms_declared = None
    for raw in data_path.read_text(errors="replace").splitlines():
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
        if not in_atoms:
            continue
        if len(fields) >= 2:
            try:
                typ = int(fields[1])
            except ValueError:
                continue
            counts[typ] = counts.get(typ, 0) + 1
    return atoms_declared, counts

def final_thermo(log_path):
    if not log_path.exists():
        return {}
    header = None
    last = None
    had_error = False
    for line in log_path.read_text(errors="replace").splitlines():
        if "ERROR" in line or "Lost atoms" in line or "Segmentation" in line:
            had_error = True
        fields = line.split()
        if fields[:2] == ["Step", "Atoms"]:
            header = fields
            continue
        if header and fields and re.match(r"^-?\\d+$", fields[0]) and len(fields) == len(header):
            last = fields
    out = dict(zip(header, last)) if header and last else {}
    out["had_error"] = had_error
    return out

rows = []
for case in ["rho1p25_main", "rho1p35_sensitivity"]:
    case_dir = Path(case)
    start = parse_counts(case_dir / "kapton_start.data")
    after = parse_counts(case_dir / "kapton_sci_after_ao.data")
    thermo = final_thermo(case_dir / "log.ao_only_sci")
    if start and after:
        start_atoms, start_counts = start
        after_atoms, after_counts = after
        polymer_start = sum(start_counts.get(i, 0) for i in [1, 2, 3, 4])
        polymer_after = sum(after_counts.get(i, 0) for i in [1, 2, 3, 4])
        ao_retained = after_counts.get(5, 0)
        polymer_loss = polymer_start - polymer_after
    else:
        start_atoms = polymer_start = polymer_after = ao_retained = polymer_loss = ""
        start_counts = after_counts = {}
    rows.append({
        "case": case,
        "status": "finished" if (case_dir / "kapton_sci_after_ao.data").exists() else "missing",
        "had_error": thermo.get("had_error", ""),
        "initial_polymer_atoms": polymer_start,
        "final_polymer_atoms": polymer_after,
        "polymer_atom_loss": polymer_loss,
        "polymer_atom_loss_percent": (100.0 * polymer_loss / polymer_start) if isinstance(polymer_loss, int) and polymer_start else "",
        "retained_incident_ao": ao_retained,
        "final_total_atoms": after[0] if after else "",
        "final_step": thermo.get("Step", ""),
        "final_temp_K": thermo.get("Temp", ""),
        "final_pe": thermo.get("PotEng", ""),
        "final_etotal": thermo.get("TotEng", ""),
    })

with open("sci_ao_only_summary.csv", "w", newline="", encoding="utf-8") as f:
    writer = csv.DictWriter(f, fieldnames=list(rows[0]))
    writer.writeheader()
    writer.writerows(rows)

with open("sci_ao_only_summary.md", "w", encoding="utf-8") as f:
    f.write("# SCI AO-only Rerun Summary\\n\\n")
    f.write("| Case | Status | Polymer atom loss | Loss (%) | Retained AO | Final atoms | Final temp (K) |\\n")
    f.write("|---|---:|---:|---:|---:|---:|---:|\\n")
    for row in rows:
        loss_pct = row["polymer_atom_loss_percent"]
        loss_pct_text = f"{loss_pct:.3f}" if isinstance(loss_pct, float) else ""
        f.write(
            f"| {row['case']} | {row['status']} | {row['polymer_atom_loss']} | "
            f"{loss_pct_text} | {row['retained_incident_ao']} | {row['final_total_atoms']} | "
            f"{row['final_temp_K']} |\\n"
        )
print("Wrote sci_ao_only_summary.md and sci_ao_only_summary.csv")
""",
        encoding="utf-8",
        newline="\n",
    )


def write_readme(out: Path) -> None:
    (out / "README.md").write_text(
        """# SCI AO-only Rerun Cases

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
""",
        encoding="utf-8",
        newline="\n",
    )


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", type=Path, default=Path("kapton_sci_ao_only"))
    parser.add_argument("--ffield", type=Path, default=Path("kapton_amorphous_model/ffield.reax"))
    parser.add_argument("--lammps-bin", default="/home/hcczs/.local/bin/lmp")
    args = parser.parse_args()

    if not args.ffield.exists():
        raise FileNotFoundError(args.ffield)
    args.out.mkdir(parents=True, exist_ok=True)

    for case, source in CASES:
        case_dir = args.out / case
        case_dir.mkdir(parents=True, exist_ok=True)
        source_path = Path(source)
        if not source_path.exists():
            raise FileNotFoundError(source_path)
        shutil.copy2(source_path, case_dir / "kapton_start.data")
        shutil.copy2(args.ffield, case_dir / "ffield.reax")
        write_input(case_dir / "in.ao_only_sci", case)

    write_runner(args.out, args.lammps_bin)
    write_summary_script(args.out)
    write_readme(args.out)
    print(f"Wrote SCI AO-only cases to {args.out}")


if __name__ == "__main__":
    main()
