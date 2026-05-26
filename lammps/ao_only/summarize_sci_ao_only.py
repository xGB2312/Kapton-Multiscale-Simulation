#!/usr/bin/env python3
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
        if header and fields and re.match(r"^-?\d+$", fields[0]) and len(fields) == len(header):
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
    f.write("# SCI AO-only Rerun Summary\n\n")
    f.write("| Case | Status | Polymer atom loss | Loss (%) | Retained AO | Final atoms | Final temp (K) |\n")
    f.write("|---|---:|---:|---:|---:|---:|---:|\n")
    for row in rows:
        loss_pct = row["polymer_atom_loss_percent"]
        loss_pct_text = f"{loss_pct:.3f}" if isinstance(loss_pct, float) else ""
        f.write(
            f"| {row['case']} | {row['status']} | {row['polymer_atom_loss']} | "
            f"{loss_pct_text} | {row['retained_incident_ao']} | {row['final_total_atoms']} | "
            f"{row['final_temp_K']} |\n"
        )
print("Wrote sci_ao_only_summary.md and sci_ao_only_summary.csv")
