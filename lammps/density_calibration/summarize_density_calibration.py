#!/usr/bin/env python3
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
        if header and fields and re.match(r"^-?\d+$", fields[0]):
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
    f.write("# Kapton Density Calibration Summary\n\n")
    if not rows:
        f.write("No cases found.\n")
    else:
        f.write("| Case | Status | Final density (g/cm3) | Final pressure (atm) | Final PE |\n")
        f.write("|---|---:|---:|---:|---:|\n")
        for row in rows:
            f.write(
                f"| {row['case']} | {row['status']} | {row['final_density_g_cm3']} | "
                f"{row['final_press_atm']} | {row['final_pe']} |\n"
            )
print("Wrote density_calibration_summary.md and density_calibration_summary.csv")
