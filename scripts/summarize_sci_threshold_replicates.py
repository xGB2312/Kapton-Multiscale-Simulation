#!/usr/bin/env python3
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
