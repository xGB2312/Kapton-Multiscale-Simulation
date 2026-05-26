#!/usr/bin/env python3
"""Prepare fixed-density Kapton calibration cases for LAMMPS/ReaxFF."""

from __future__ import annotations

import argparse
import math
import shutil
from dataclasses import dataclass
from pathlib import Path

from analyze_kapton_density import AVOGADRO, ANG3_TO_CM3, read_lammps_data


ELEMENTS = {
    1: "C",
    2: "H",
    3: "N",
    4: "O",
}


@dataclass
class Atom:
    atom_id: int
    type_id: int
    charge: float
    x: float
    y: float
    z: float


def parse_atoms(path: Path) -> list[Atom]:
    lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
    atoms: list[Atom] = []
    in_atoms = False
    for raw in lines:
        line = raw.strip()
        if not line:
            continue
        if line.startswith("Atoms"):
            in_atoms = True
            continue
        if in_atoms and line[0].isalpha() and not line[0].isdigit():
            break
        if not in_atoms or line.startswith("#"):
            continue
        fields = line.split()
        if len(fields) < 6:
            continue
        try:
            atoms.append(
                Atom(
                    atom_id=int(fields[0]),
                    type_id=int(fields[1]),
                    charge=float(fields[2]),
                    x=float(fields[3]),
                    y=float(fields[4]),
                    z=float(fields[5]),
                )
            )
        except ValueError:
            continue
    atoms.sort(key=lambda atom: atom.atom_id)
    return atoms


def write_scaled_data(
    out_path: Path,
    source_summary,
    atoms: list[Atom],
    target_density: float,
) -> float:
    mass_g = source_summary.total_mass_amu / AVOGADRO
    target_volume = mass_g / target_density / ANG3_TO_CM3
    new_box = target_volume ** (1.0 / 3.0)

    old_lx = source_summary.xhi - source_summary.xlo
    old_ly = source_summary.yhi - source_summary.ylo
    old_lz = source_summary.zhi - source_summary.zlo

    with out_path.open("w", encoding="utf-8", newline="\n") as f:
        f.write(
            "LAMMPS data file: Kapton fixed-density calibration model "
            f"rho={target_density:.3f} g/cm3\n\n"
        )
        f.write(f"{len(atoms)} atoms\n")
        f.write(f"{source_summary.atom_types} atom types\n\n")
        f.write(f"0.000000 {new_box:.9f} xlo xhi\n")
        f.write(f"0.000000 {new_box:.9f} ylo yhi\n")
        f.write(f"0.000000 {new_box:.9f} zlo zhi\n\n")

        f.write("Masses\n\n")
        for type_id in sorted(source_summary.masses):
            element = ELEMENTS.get(type_id, "")
            label = f" # {element}" if element else ""
            f.write(f"{type_id} {source_summary.masses[type_id]:.6f}{label}\n")

        f.write("\nAtoms # charge\n\n")
        for atom in atoms:
            fx = (atom.x - source_summary.xlo) / old_lx
            fy = (atom.y - source_summary.ylo) / old_ly
            fz = (atom.z - source_summary.zlo) / old_lz
            x = (fx % 1.0) * new_box
            y = (fy % 1.0) * new_box
            z = (fz % 1.0) * new_box
            f.write(
                f"{atom.atom_id} {atom.type_id} {atom.charge:.12g} "
                f"{x:.9f} {y:.9f} {z:.9f}\n"
            )

    return new_box


def write_lammps_input(case_dir: Path, label: str) -> None:
    (case_dir / "in.stabilize_density").write_text(
        f"""# Fixed-density Kapton stabilization for SCI screening: {label}
units           real
atom_style      charge
boundary        p p p
read_data       kapton_scaled.data

pair_style      reaxff NULL
pair_coeff      * * ffield.reax C H N O
fix             qeq all qeq/reaxff 1 0.0 10.0 1.0e-6 reaxff

neighbor        2.0 bin
neigh_modify    every 10 delay 0 check yes

timestep        0.1
thermo          250
thermo_style    custom step temp press density pe etotal

min_style       cg
minimize        0.0 1.0e-4 5000 50000

reset_timestep  0
timestep        0.05
velocity        all create 50.0 918273 mom yes rot yes dist gaussian
fix             warm all nvt temp 50.0 300.0 100.0
run             5000
unfix           warm

timestep        0.1
fix             hold all nvt temp 300.0 300.0 100.0
run             10000
unfix           hold

write_data      kapton_density_stabilized.data
write_dump      all custom kapton_density_stabilized.xyz id type q x y z
""",
        encoding="utf-8",
        newline="\n",
    )


def write_runner(out_dir: Path, lammps_bin: str) -> None:
    (out_dir / "run_density_calibration_wsl.sh").write_text(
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

for case_dir in rho_*; do
  [[ -d "$case_dir" ]] || continue
  echo "===== Running $case_dir ====="
  (
    cd "$case_dir"
    run_lammps in.stabilize_density | tee log.stabilize_density
  )
done

python3 summarize_density_calibration.py
""",
        encoding="utf-8",
        newline="\n",
    )


def write_summarizer(out_dir: Path) -> None:
    (out_dir / "summarize_density_calibration.py").write_text(
        """#!/usr/bin/env python3
from pathlib import Path
import csv
import re

def final_thermo(log_path):
    if not log_path.exists():
        return {}
    header = None
    last = None
    for line in log_path.read_text(errors="replace").splitlines():
        fields = line.split()
        if fields[:2] == ["Step", "Temp"]:
            header = fields
            continue
        if header and fields and re.match(r"^-?\\d+$", fields[0]):
            if len(fields) == len(header):
                last = fields
    return dict(zip(header, last)) if header and last else {}

rows = []
for case_dir in sorted(Path(".").glob("rho_*")):
    if not case_dir.is_dir():
        continue
    thermo = final_thermo(case_dir / "log.stabilize_density")
    rows.append({
        "case": case_dir.name,
        "status": "finished" if (case_dir / "kapton_density_stabilized.data").exists() else "missing",
        "final_step": thermo.get("Step", ""),
        "final_temp_K": thermo.get("Temp", ""),
        "final_press_atm": thermo.get("Press", ""),
        "final_density_g_cm3": thermo.get("Density", ""),
        "final_pe": thermo.get("PotEng", ""),
        "final_etotal": thermo.get("TotEng", ""),
    })

with open("density_calibration_summary.csv", "w", newline="", encoding="utf-8") as f:
    writer = csv.DictWriter(f, fieldnames=list(rows[0]) if rows else ["case"])
    writer.writeheader()
    writer.writerows(rows)

with open("density_calibration_summary.md", "w", encoding="utf-8") as f:
    f.write("# Kapton Density Calibration Summary\\n\\n")
    if not rows:
        f.write("No cases found.\\n")
    else:
        f.write("| Case | Status | Final density (g/cm3) | Final pressure (atm) | Final PE |\\n")
        f.write("|---|---:|---:|---:|---:|\\n")
        for row in rows:
            f.write(
                f"| {row['case']} | {row['status']} | {row['final_density_g_cm3']} | "
                f"{row['final_press_atm']} | {row['final_pe']} |\\n"
            )
print("Wrote density_calibration_summary.md and density_calibration_summary.csv")
""",
        encoding="utf-8",
        newline="\n",
    )


def write_readme(out_dir: Path, source_summary, targets: list[float], boxes: dict[float, float]) -> None:
    rows = "\n".join(
        f"| {rho:.3f} | {boxes[rho]:.3f} | rho_{str(rho).replace('.', 'p')} |"
        for rho in targets
    )
    (out_dir / "README.md").write_text(
        f"""# Kapton Density Calibration for SCI Manuscript

Current relaxed model density: {source_summary.density_g_cm3:.4f} g/cm3.

The current model is useful as a workflow proof, but it is too low for publication-level
Kapton property claims. These fixed-density cases test whether the same Kapton network can
remain numerically stable at densities closer to reported Kapton film density.

| Target density (g/cm3) | Cubic box length (A) | Folder |
|---:|---:|---|
{rows}

Run in WSL:

```bash
cd /mnt/c/Users/92702/Documents/Codex/2026-05-12/new-chat/kapton_density_calibration
bash run_density_calibration_wsl.sh
```

If the 1.42 g/cm3 case is unstable, use the highest stable case between 1.25 and
1.42 g/cm3, report it transparently, and run at least three independent samples for
SCI submission.
""",
        encoding="utf-8",
        newline="\n",
    )


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--source",
        type=Path,
        default=Path("kapton_amorphous_model/kapton_amorphous_relaxed.data"),
    )
    parser.add_argument("--ffield", type=Path, default=Path("kapton_amorphous_model/ffield.reax"))
    parser.add_argument("--out", type=Path, default=Path("kapton_density_calibration"))
    parser.add_argument("--lammps-bin", default="/home/hcczs/.local/bin/lmp")
    parser.add_argument(
        "--targets",
        nargs="+",
        type=float,
        default=[1.10, 1.25, 1.35, 1.42],
        help="target densities in g/cm3",
    )
    args = parser.parse_args()

    source_summary = read_lammps_data(args.source)
    atoms = parse_atoms(args.source)
    if source_summary.atoms != len(atoms):
        raise ValueError(f"Expected {source_summary.atoms} atoms, parsed {len(atoms)}")
    if not args.ffield.exists():
        raise FileNotFoundError(args.ffield)

    args.out.mkdir(parents=True, exist_ok=True)
    shutil.copy2(args.ffield, args.out / "ffield.reax")
    boxes: dict[float, float] = {}

    for rho in args.targets:
        label = f"rho_{str(rho).replace('.', 'p')}"
        case_dir = args.out / label
        case_dir.mkdir(parents=True, exist_ok=True)
        shutil.copy2(args.ffield, case_dir / "ffield.reax")
        boxes[rho] = write_scaled_data(case_dir / "kapton_scaled.data", source_summary, atoms, rho)
        write_lammps_input(case_dir, label)

    write_runner(args.out, args.lammps_bin)
    write_summarizer(args.out)
    write_readme(args.out, source_summary, args.targets, boxes)
    print(f"Wrote density calibration cases to {args.out}")
    print(f"Current density: {source_summary.density_g_cm3:.4f} g/cm3")


if __name__ == "__main__":
    main()
