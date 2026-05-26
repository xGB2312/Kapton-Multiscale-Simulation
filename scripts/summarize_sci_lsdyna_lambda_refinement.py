#!/usr/bin/env python3
"""Summarize refined LS-DYNA AO/UV lambda threshold cases."""

from __future__ import annotations

import csv
import re
from pathlib import Path


ROOT = Path("lsdyna_sci_ao_uv_lambda_refinement")
CASES = ["lambda_6p0", "lambda_7p0", "lambda_8p0", "lambda_9p0"]
FLOAT = r"[-+]?(?:\d+\.\d*|\.\d+|\d+)(?:[Ee][-+]?\d+)?"


def failed_elements(text: str) -> tuple[int, float | None]:
    ids = set(int(m.group(1)) for m in re.finditer(r"solid element\s+(\d+)\s+failed", text))
    times = [float(m.group(1)) for m in re.finditer(r"failed at time\s+(" + FLOAT + ")", text)]
    return len(ids), min(times) if times else None


def deleted_nodes(text: str) -> int:
    ids = set(int(m.group(1)) for m in re.finditer(r"node\s+number\s+(\d+)\s+deleted", text))
    return len(ids)


def message_value(text: str, label: str) -> float | None:
    vals = [float(m.group(1)) for m in re.finditer(re.escape(label) + r"\s*=\s*(" + FLOAT + ")", text)]
    return vals[-1] if vals else None


def normal(text: str) -> bool:
    return "N o r m a l    t e r m i n a t i o n" in text


def lam_from_case(case: str) -> float:
    return float(case.replace("lambda_", "").replace("p", "."))


def main() -> None:
    rows = []
    for case in CASES:
        messag_path = ROOT / case / "messag"
        text = messag_path.read_text(errors="ignore") if messag_path.exists() else ""
        fail, first = failed_elements(text)
        rows.append(
            {
                "case": case,
                "lambda": lam_from_case(case),
                "status": "normal" if normal(text) else "missing_or_check",
                "warning_count": len(re.findall(r"\*\*\* Warning", text)),
                "failed_solid_elements": fail,
                "deleted_nodes": deleted_nodes(text),
                "first_failure_time_ms": first,
                "problem_time_ms": message_value(text, "Problem time"),
            }
        )

    csv_path = ROOT / "lambda_refinement_summary.csv"
    with csv_path.open("w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)

    md = [
        "# AO/UV Lambda Threshold Refinement Summary",
        "",
        "| Case | lambda | Status | Warnings | Failed solids | Deleted nodes | First failure time (ms) |",
        "|---|---:|---|---:|---:|---:|---:|",
    ]
    for row in rows:
        first = "" if row["first_failure_time_ms"] is None else f"{row['first_failure_time_ms']:.6g}"
        md.append(
            f"| {row['case']} | {row['lambda']:.1f} | {row['status']} | {row['warning_count']} | "
            f"{row['failed_solid_elements']} | {row['deleted_nodes']} | {first} |"
        )

    failed = [row for row in rows if row["failed_solid_elements"] > 0]
    if failed:
        first_failed = min(failed, key=lambda row: row["lambda"])
        md.extend(
            [
                "",
                "## Threshold",
                "",
                f"The first refined case with element failure is lambda = {first_failed['lambda']:.1f}.",
            ]
        )
    else:
        md.extend(["", "## Threshold", "", "No refined lambda case failed; threshold remains above 9 and below or near 10."])

    md_path = ROOT / "lambda_refinement_summary.md"
    md_path.write_text("\n".join(md) + "\n", encoding="utf-8")
    print(csv_path)
    print(md_path)


if __name__ == "__main__":
    main()
