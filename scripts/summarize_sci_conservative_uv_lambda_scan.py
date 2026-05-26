#!/usr/bin/env python3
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
