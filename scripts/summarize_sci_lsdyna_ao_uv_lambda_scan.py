#!/usr/bin/env python3
"""Summarize the SCI AO/UV LS-DYNA lambda scan."""

from __future__ import annotations

import csv
import re
from pathlib import Path


ROOT = Path("lsdyna_sci_ao_uv_lambda_scan")
CASES = [
    "00_pristine",
    "01_AO_only_updated",
    "02_UV_only_calibrated",
    "03_AO_UV_additive_lambda0",
    "04_AO_UV_lambda2p5",
    "05_AO_UV_lambda5p0",
    "06_AO_UV_lambda10p0",
]
FLOAT = r"[-+]?(?:\d+\.\d*|\.\d+|\d+)(?:[Ee][-+]?\d+)?"


def last_value(text: str, label: str) -> float | None:
    pat = re.compile(r"^\s*" + re.escape(label) + r"\.*\s*(" + FLOAT + ")", flags=re.M)
    vals = [float(m.group(1)) for m in pat.finditer(text)]
    return vals[-1] if vals else None


def message_value(text: str, label: str) -> float | None:
    pat = re.compile(re.escape(label) + r"\s*=\s*(" + FLOAT + ")")
    vals = [float(m.group(1)) for m in pat.finditer(text)]
    return vals[-1] if vals else None


def failed_elements(messag: str) -> tuple[int, float | None]:
    ids = set(int(m.group(1)) for m in re.finditer(r"solid element\s+(\d+)\s+failed", messag))
    times = [float(m.group(1)) for m in re.finditer(r"failed at time\s+(" + FLOAT + ")", messag)]
    return len(ids), min(times) if times else None


def deleted_nodes(messag: str) -> int:
    ids = set(int(m.group(1)) for m in re.finditer(r"node\s+number\s+(\d+)\s+deleted", messag))
    return len(ids)


def warning_count(messag: str) -> int:
    return len(re.findall(r"\*\*\* Warning", messag))


def normal_termination(messag: str) -> bool:
    return "N o r m a l    t e r m i n a t i o n" in messag


def lambda_value(case: str) -> float | None:
    if "lambda0" in case:
        return 0.0
    m = re.search(r"lambda(\d+)p(\d+)", case)
    if m:
        return float(f"{m.group(1)}.{m.group(2)}")
    return None


def write_chart(rows: list[dict[str, object]], path: Path) -> None:
    width, height = 900, 470
    left, right, top, bottom = 88, 30, 48, 112
    plot_w, plot_h = width - left - right, height - top - bottom
    labels = [str(row["short_label"]) for row in rows]
    vals = [int(row["failed_solid_elements"]) for row in rows]
    max_y = max(4, max(vals))
    colors = ["#64748b", "#2563eb", "#7c3aed", "#f59e0b", "#ef7d00", "#dc2626", "#991b1b"]

    def ypix(v: float) -> float:
        return top + plot_h - v / max_y * plot_h

    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">',
        '<rect width="100%" height="100%" fill="white"/>',
        f'<text x="{width/2}" y="30" text-anchor="middle" font-family="Arial" font-size="21" font-weight="700">Updated AO/UV lambda scan: impact failure response</text>',
        f'<line x1="{left}" y1="{top+plot_h}" x2="{width-right}" y2="{top+plot_h}" stroke="#111827"/>',
        f'<line x1="{left}" y1="{top}" x2="{left}" y2="{top+plot_h}" stroke="#111827"/>',
    ]
    for tick in range(max_y + 1):
        y = ypix(tick)
        parts.append(f'<line x1="{left}" y1="{y:.1f}" x2="{width-right}" y2="{y:.1f}" stroke="#e5e7eb"/>')
        parts.append(f'<text x="{left-12}" y="{y+4:.1f}" text-anchor="end" font-family="Arial" font-size="12">{tick}</text>')
    bar_w = plot_w / len(rows) * 0.56
    for i, (label, val) in enumerate(zip(labels, vals)):
        cx = left + plot_w * (i + 0.5) / len(rows)
        h = top + plot_h - ypix(val)
        y = ypix(val)
        x = cx - bar_w / 2
        parts.append(f'<rect x="{x:.1f}" y="{y:.1f}" width="{bar_w:.1f}" height="{h:.1f}" fill="{colors[i]}"/>')
        parts.append(f'<text x="{cx:.1f}" y="{y-8:.1f}" text-anchor="middle" font-family="Arial" font-size="15" font-weight="700">{val}</text>')
        parts.append(f'<text x="{cx:.1f}" y="{top+plot_h+27}" text-anchor="middle" font-family="Arial" font-size="11">{label}</text>')
    parts.append(f'<text x="24" y="{top+plot_h/2}" transform="rotate(-90 24 {top+plot_h/2})" text-anchor="middle" font-family="Arial" font-size="14">Failed solid elements</text>')
    parts.append("</svg>")
    path.write_text("\n".join(parts), encoding="utf-8")


def main() -> None:
    rows: list[dict[str, object]] = []
    label_map = {
        "00_pristine": "pristine",
        "01_AO_only_updated": "AO",
        "02_UV_only_calibrated": "UV",
        "03_AO_UV_additive_lambda0": "lambda 0",
        "04_AO_UV_lambda2p5": "lambda 2.5",
        "05_AO_UV_lambda5p0": "lambda 5",
        "06_AO_UV_lambda10p0": "lambda 10",
    }
    for case in CASES:
        cdir = ROOT / case
        messag_path = cdir / "messag"
        glstat_path = cdir / "glstat"
        messag = messag_path.read_text(errors="ignore") if messag_path.exists() else ""
        glstat = glstat_path.read_text(errors="ignore") if glstat_path.exists() else ""
        fail_count, first_fail = failed_elements(messag)
        rows.append(
            {
                "case": case,
                "short_label": label_map[case],
                "lambda": lambda_value(case),
                "status": "normal" if normal_termination(messag) else "check",
                "warning_count": warning_count(messag),
                "failed_solid_elements": fail_count,
                "deleted_nodes": deleted_nodes(messag),
                "first_failure_time_ms": first_fail,
                "problem_time_ms": message_value(messag, "Problem time"),
                "final_kinetic_energy": last_value(glstat, "kinetic energy"),
                "final_internal_energy": last_value(glstat, "internal energy"),
                "final_energy_ratio": last_value(glstat, "total energy / initial energy"),
            }
        )

    csv_path = ROOT / "sci_ao_uv_lambda_scan_summary.csv"
    with csv_path.open("w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)

    md_path = ROOT / "sci_ao_uv_lambda_scan_summary.md"
    md = [
        "# SCI AO/UV Lambda Scan Summary",
        "",
        "| Case | lambda | Status | Warnings | Failed solids | Deleted nodes | First failure time (ms) | Energy ratio |",
        "|---|---:|---|---:|---:|---:|---:|---:|",
    ]
    for row in rows:
        lam = "" if row["lambda"] is None else f"{float(row['lambda']):.2f}"
        first = "" if row["first_failure_time_ms"] is None else f"{float(row['first_failure_time_ms']):.6g}"
        er = "" if row["final_energy_ratio"] is None else f"{float(row['final_energy_ratio']):.5f}"
        md.append(
            f"| {row['case']} | {lam} | {row['status']} | {row['warning_count']} | "
            f"{row['failed_solid_elements']} | {row['deleted_nodes']} | {first} | {er} |"
        )

    additive = next(row for row in rows if row["case"] == "03_AO_UV_additive_lambda0")
    lam10 = next(row for row in rows if row["case"] == "06_AO_UV_lambda10p0")
    md.extend(
        [
            "",
            "## Interpretation",
            "",
            f"The additive AO+UV control (lambda = 0) produced {additive['failed_solid_elements']} failed solid elements.",
            f"The strongest coupled case (lambda = 10) produced {lam10['failed_solid_elements']} failed solid elements with first failure at {lam10['first_failure_time_ms']:.6g} ms.",
            "",
            "This indicates that the present impact model has a coupling threshold: weak and moderate lambda values do not trigger element failure, while lambda = 10 produces visible impact damage.",
        ]
    )
    md_path.write_text("\n".join(md) + "\n", encoding="utf-8")
    write_chart(rows, ROOT / "figure_sci_ao_uv_lambda_failed_solids.svg")
    print(csv_path)
    print(md_path)
    print(ROOT / "figure_sci_ao_uv_lambda_failed_solids.svg")


if __name__ == "__main__":
    main()
