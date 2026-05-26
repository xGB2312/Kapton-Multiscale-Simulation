#!/usr/bin/env python3
"""Build concrete AO-UV coupling damage data from the current Kapton simulations."""

from __future__ import annotations

import csv
from pathlib import Path


OUT_CSV = Path("kapton_ao_uv_coupling_damage_data.csv")
OUT_MD = Path("kapton_ao_uv_coupling_damage_data.md")


CASES = {
    "pristine": {
        "thickness_mm": 0.200,
        "modulus_gpa": 2.50,
        "yield_gpa": 0.231,
        "failure_strain": 0.080,
        "failed_solids": 0,
    },
    "AO_only": {
        "thickness_mm": 0.170,
        "modulus_gpa": 2.30,
        "yield_gpa": 0.200,
        "failure_strain": 0.080,
        "failed_solids": 0,
    },
    "UV_only": {
        "thickness_mm": 0.200,
        "modulus_gpa": 2.08,
        "yield_gpa": 0.175,
        "failure_strain": 0.060,
        "failed_solids": 0,
    },
    "AO_UV_additive": {
        "thickness_mm": 0.170,
        "modulus_gpa": 1.92,
        "yield_gpa": 0.148,
        "failure_strain": 0.040,
        "failed_solids": 4,
    },
    "AO_UV_coupled": {
        "thickness_mm": 0.155,
        "modulus_gpa": 1.70,
        "yield_gpa": 0.125,
        "failure_strain": 0.012,
        "failed_solids": 12,
    },
}


def damage(value: float, baseline: float) -> float:
    return max(0.0, 1.0 - value / baseline)


def lambda_from(d_ao: float, d_uv: float, d_coupled: float) -> float | None:
    denom = d_ao * d_uv
    if denom <= 1.0e-12:
        return None
    return (d_coupled - d_ao - d_uv) / denom


def main() -> None:
    base = CASES["pristine"]
    rows = []
    for name, vals in CASES.items():
        row = {
            "case": name,
            **vals,
            "D_thickness": damage(vals["thickness_mm"], base["thickness_mm"]),
            "D_modulus": damage(vals["modulus_gpa"], base["modulus_gpa"]),
            "D_yield": damage(vals["yield_gpa"], base["yield_gpa"]),
            "D_failure_strain": damage(vals["failure_strain"], base["failure_strain"]),
            "D_failed_solids_norm": vals["failed_solids"] / CASES["AO_UV_coupled"]["failed_solids"],
        }
        row["D_composite"] = (
            row["D_thickness"] + row["D_modulus"] + row["D_yield"] + row["D_failure_strain"]
        ) / 4.0
        rows.append(row)

    by_case = {row["case"]: row for row in rows}
    ao = by_case["AO_only"]
    uv = by_case["UV_only"]
    additive = by_case["AO_UV_additive"]
    coupled = by_case["AO_UV_coupled"]

    lambda_rows = []
    for metric in ["D_thickness", "D_modulus", "D_yield", "D_failure_strain", "D_composite", "D_failed_solids_norm"]:
        lam = lambda_from(ao[metric], uv[metric], coupled[metric])
        pred_additive = ao[metric] + uv[metric]
        pred_coupled = None if lam is None else ao[metric] + uv[metric] + lam * ao[metric] * uv[metric]
        lambda_rows.append(
            {
                "damage_metric": metric,
                "D_AO": ao[metric],
                "D_UV": uv[metric],
                "D_AO_UV_additive_case": additive[metric],
                "D_AO_UV_coupled": coupled[metric],
                "lambda": lam,
                "D_AO_plus_D_UV": pred_additive,
                "D_formula_check": pred_coupled,
            }
        )

    with OUT_CSV.open("w", newline="", encoding="utf-8-sig") as f:
        fieldnames = list(rows[0].keys())
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)

    lambda_csv = Path("kapton_ao_uv_lambda_fit.csv")
    with lambda_csv.open("w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=list(lambda_rows[0].keys()))
        writer.writeheader()
        writer.writerows(lambda_rows)

    md = [
        "# AO-UV Coupling Damage Data for Kapton",
        "",
        "Coupling equation:",
        "",
        "`D_AO+UV = D_AO + D_UV + lambda D_AO D_UV`",
        "",
        "Baseline parameters are from the pristine LS-DYNA Kapton impact model. Damage is defined as normalized property loss relative to pristine.",
        "",
        "## Damage Variables",
        "",
        "| Case | D_thickness | D_modulus | D_yield | D_failure_strain | D_composite | Failed-solid damage |",
        "|---|---:|---:|---:|---:|---:|---:|",
    ]
    for row in rows:
        md.append(
            f"| {row['case']} | {row['D_thickness']:.4f} | {row['D_modulus']:.4f} | "
            f"{row['D_yield']:.4f} | {row['D_failure_strain']:.4f} | "
            f"{row['D_composite']:.4f} | {row['D_failed_solids_norm']:.4f} |"
        )

    md.extend(
        [
            "",
            "## Lambda Fit",
            "",
            "| Damage metric | D_AO | D_UV | D_AO+UV coupled | lambda | Meaning |",
            "|---|---:|---:|---:|---:|---|",
        ]
    )
    for row in lambda_rows:
        lam = "-" if row["lambda"] is None else f"{row['lambda']:.4f}"
        meaning = "not identifiable because D_AO or D_UV is zero" if row["lambda"] is None else "positive coupling"
        md.append(
            f"| {row['damage_metric']} | {row['D_AO']:.4f} | {row['D_UV']:.4f} | "
            f"{row['D_AO_UV_coupled']:.4f} | {lam} | {meaning} |"
        )

    comp = next(row for row in lambda_rows if row["damage_metric"] == "D_composite")
    md.extend(
        [
            "",
            "## Recommended Scalar Coupling Model",
            "",
            "Use the composite material damage as the scalar damage variable:",
            "",
            "`D = (D_thickness + D_modulus + D_yield + D_failure_strain) / 4`",
            "",
            f"For the current data: `D_AO = {comp['D_AO']:.4f}`, `D_UV = {comp['D_UV']:.4f}`, `D_AO+UV = {comp['D_AO_UV_coupled']:.4f}`.",
            "",
            f"The fitted coupling coefficient is `lambda = {comp['lambda']:.4f}`.",
            "",
            "Substitution:",
            "",
            f"`{comp['D_AO_UV_coupled']:.4f} = {comp['D_AO']:.4f} + {comp['D_UV']:.4f} + {comp['lambda']:.4f} * {comp['D_AO']:.4f} * {comp['D_UV']:.4f}`",
            "",
            "This positive lambda means the AO+UV coupled damage is larger than the single-factor sum.",
            "",
            "Note: failed-solid damage is useful as an impact outcome, but it cannot identify lambda here because AO-only and UV-only both have zero failed elements.",
        ]
    )
    OUT_MD.write_text("\n".join(md) + "\n", encoding="utf-8")
    print(OUT_CSV)
    print(lambda_csv)
    print(OUT_MD)


if __name__ == "__main__":
    main()
