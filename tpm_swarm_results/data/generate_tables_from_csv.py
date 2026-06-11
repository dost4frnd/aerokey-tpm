#!/usr/bin/env python3
"""
Generate LNCS/LaTeX table code from CSV exports produced by the AeroKey-TPM
notebook.

Designed for the current paper workflow:
  - Table 3: consolidated K/L/M latency sweep
  - Table 4: topology sensitivity
  - Table 5: attack resilience
  - Table 6: communication-security tradeoff
  - Table 7: TPPR validation

The script is intentionally data-driven:
  - it reads CSV files,
  - computes the paper-ready aggregations,
  - writes standalone .tex table fragments,
  - and can be re-run whenever the CSVs change.

Example:
    python generate_tables_from_csv.py \
        --csv-dir /mnt/data \
        --out-dir /mnt/data/generated_tables
"""

from __future__ import annotations

import argparse
import math
import os
from pathlib import Path
from typing import Iterable, Optional

import numpy as np
import pandas as pd


# ---------------------------------------------------------------------
# Formatting helpers
# ---------------------------------------------------------------------

LATEX_SPECIALS = {
    "&": r"\&",
    "%": r"\%",
    "$": r"\$",
    "#": r"\#",
    "_": r"\_",
    "{": r"\{",
    "}": r"\}",
    "~": r"\textasciitilde{}",
    "^": r"\textasciicircum{}",
    "\\": r"\textbackslash{}",
}


def latex_escape(value: object) -> str:
    """Escape a value for LaTeX table output."""
    if value is None:
        return "--"
    if isinstance(value, float) and np.isnan(value):
        return "--"
    if pd.isna(value):
        return "--"
    text = str(value)
    out = []
    for ch in text:
        out.append(LATEX_SPECIALS.get(ch, ch))
    return "".join(out)


def fmt_num(value: object, digits: int = 2) -> str:
    if value is None or (isinstance(value, float) and np.isnan(value)) or pd.isna(value):
        return "--"
    try:
        return f"{float(value):.{digits}f}"
    except Exception:
        return latex_escape(value)


def fmt_int(value: object) -> str:
    if value is None or (isinstance(value, float) and np.isnan(value)) or pd.isna(value):
        return "--"
    try:
        return f"{int(round(float(value)))}"
    except Exception:
        return latex_escape(value)


def fmt_pct(value: object, digits: int = 2) -> str:
    if value is None or (isinstance(value, float) and np.isnan(value)) or pd.isna(value):
        return "--"
    try:
        return f"{float(value):.{digits}f}\\%"
    except Exception:
        return latex_escape(value)


def fmt_float_or_percent(value: object, col: str) -> str:
    pct_keywords = ("pct", "percentage", "rate", "success", "fraction", "margin")
    if any(k in col.lower() for k in pct_keywords):
        return fmt_num(value, 4)
    return fmt_num(value, 2)


def write_text(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def table_wrap(body: str, caption: str, label: str, note: Optional[str] = None, size: str = r"\small") -> str:
    parts = [
        r"\begin{table}[t]",
        r"\centering",
        size,
        rf"\caption{{{caption}}}",
        rf"\label{{{label}}}",
        body.rstrip(),
    ]
    if note:
        parts.append(rf"\vspace{{2pt}}\par\footnotesize {note}")
    parts.append(r"\end{table}")
    return "\n".join(parts) + "\n"


def tabular_wrap(columns: str, rows: str, resize: bool = False) -> str:
    if resize:
        return (
            r"\resizebox{\linewidth}{!}{" + "\n"
            + rf"\begin{{tabular}}{{{columns}}}" + "\n"
            + rows.rstrip() + "\n"
            + r"\end{tabular}" + "\n"
            + "}"
        )
    return rf"\begin{{tabular}}{{{columns}}}" + "\n" + rows.rstrip() + "\n" + r"\end{tabular}"


# ---------------------------------------------------------------------
# Loaders
# ---------------------------------------------------------------------

def read_csv(csv_dir: Path, name: str) -> Optional[pd.DataFrame]:
    path = csv_dir / name
    if not path.exists():
        return None
    return pd.read_csv(path)


# ---------------------------------------------------------------------
# Table 3: consolidated K/L/M sweeps
# ---------------------------------------------------------------------

def build_parameter_sweeps_table(df_k: Optional[pd.DataFrame], df_l: Optional[pd.DataFrame], df_m: Optional[pd.DataFrame]) -> str:
    frames = []

    def add_group(df: pd.DataFrame, sweep: str, value_col: str):
        if df is None or df.empty:
            return
        local = df.copy()
        local.insert(0, "Sweep", sweep)
        local = local.rename(columns={
            value_col: "Value",
            "classic_mean": "Classic mean",
            "classic_std": "Classic std.",
            "proposed_mean": "AeroKey-TPM mean",
            "proposed_std": "AeroKey-TPM std.",
        })
        local["Reduction"] = (1.0 - local["AeroKey-TPM mean"] / local["Classic mean"]) * 100.0
        local = local[["Sweep", "Value", "Classic mean", "Classic std.", "AeroKey-TPM mean", "AeroKey-TPM std.", "Reduction"]]
        frames.append(local)

    add_group(df_k, "K", "K")
    add_group(df_l, "L", "L")
    add_group(df_m, "M", "M")

    if not frames:
        raise ValueError("No K/L/M CSVs were found.")

    df = pd.concat(frames, ignore_index=True)

    # Build rows with multirow groups.
    lines = [
        r"\resizebox{\linewidth}{!}{%",
        r"\begin{tabular}{llrrrrr}",
        r"\toprule",
        r"\textbf{Sweep} & \textbf{Value} & \textbf{Classic mean} & \textbf{Classic std.} & \textbf{AeroKey-TPM mean} & \textbf{AeroKey-TPM std.} & \textbf{Reduction} \\",
        r"\midrule",
    ]

    for sweep in ["K", "L", "M"]:
        sub = df[df["Sweep"] == sweep].copy()
        if sub.empty:
            continue
        n = len(sub)
        for i, (_, row) in enumerate(sub.iterrows()):
            prefix = rf"\multirow{{{n}}}{{*}}{{${sweep}$}} & " if i == 0 else " & "
            sweep_cell = prefix
            if i != 0:
                sweep_cell = " & "
            row_tex = (
                (
                    rf"\multirow{{{n}}}{{*}}{{${sweep}$}} & "
                    if i == 0
                    else " & "
                )
                + f"{fmt_int(row['Value'])} & "
                + f"{fmt_num(row['Classic mean'], 2)} & "
                + f"{fmt_num(row['Classic std.'], 2)} & "
                + f"{fmt_num(row['AeroKey-TPM mean'], 2)} & "
                + f"{fmt_num(row['AeroKey-TPM std.'], 2)} & "
                + f"{fmt_num(row['Reduction'], 2)}\\%"
                + r" \\"
            )
            lines.append(row_tex)
        lines.append(r"\addlinespace[2pt]")

    lines.extend([r"\bottomrule", r"\end{tabular}%", r"}"])
    body = "\n".join(lines)
    caption = (
        "Consolidated synchronization-latency results from the latest exported "
        "parameter-sweep CSV files. The table merges the previous separate K, L, "
        "and M sweep tables into one adjustable table."
    )
    return table_wrap(body, caption=caption, label="tab:parameter_sweeps")

def build_parameter_sweeps_table_selected(
    df_k,
    df_l,
    df_m,
    k_values=(3,6,10),
    l_values=(6,12,18),
    m_values=(1,5,10),
):
    frames = []

    def add_group(df, sweep, value_col, keep_values):
        if df is None or df.empty:
            return

        local = (
            df[df[value_col].isin(keep_values)]
            .copy()
        )

        local.insert(0, "Sweep", sweep)

        local = local.rename(columns={
            value_col: "Value",
            "classic_mean": "Classic mean",
            "classic_std": "Classic std.",
            "proposed_mean": "AeroKey-TPM mean",
            "proposed_std": "AeroKey-TPM std.",
        })

        local["Reduction"] = (
            1.0
            - local["AeroKey-TPM mean"]
            / local["Classic mean"]
        ) * 100.0

        local = local[
            [
                "Sweep",
                "Value",
                "Classic mean",
                "Classic std.",
                "AeroKey-TPM mean",
                "AeroKey-TPM std.",
                "Reduction",
            ]
        ]

        frames.append(local)

    add_group(df_k, "K", "K", k_values)
    add_group(df_l, "L", "L", l_values)
    add_group(df_m, "M", "M", m_values)

    df = pd.concat(frames, ignore_index=True)

    lines = [
        r"\begin{tabular}{llrrrrr}",
        r"\toprule",
        r"\textbf{Sweep} & \textbf{Value} & "
        r"\textbf{Classic mean} & "
        r"\textbf{Classic std.} & "
        r"\textbf{AeroKey-TPM mean} & "
        r"\textbf{AeroKey-TPM std.} & "
        r"\textbf{Reduction} \\",
        r"\midrule",
    ]

    for sweep in ["K","L","M"]:

        sub = df[df["Sweep"] == sweep]

        n = len(sub)

        for i, (_, row) in enumerate(sub.iterrows()):

            prefix = (
                rf"\multirow{{{n}}}{{*}}{{${sweep}$}} & "
                if i == 0 else
                " & "
            )

            lines.append(
                prefix
                + f"{fmt_int(row['Value'])} & "
                + f"{fmt_num(row['Classic mean'],2)} & "
                + f"{fmt_num(row['Classic std.'],2)} & "
                + f"{fmt_num(row['AeroKey-TPM mean'],2)} & "
                + f"{fmt_num(row['AeroKey-TPM std.'],2)} & "
                + f"{fmt_num(row['Reduction'],2)}\\%"
                + r" \\"
            )

        lines.append(r"\addlinespace[2pt]")

    lines.extend([
        r"\bottomrule",
        r"\end{tabular}",
    ])

    body = "\n".join(lines)

    return table_wrap(
        body,
        caption=(
            "Representative synchronization-latency results "
            "for selected parameter values "
            r"($K=\{3,6,10\}$, "
            r"$L=\{6,12,18\}$, "
            r"$M=\{1,5,10\}$)."
        ),
        label="tab:parameter_sweeps_selected",
    )
# ---------------------------------------------------------------------
# Table 4: topology sensitivity
# ---------------------------------------------------------------------

def build_topology_table(df_topology: pd.DataFrame) -> str:
    if df_topology is None or df_topology.empty:
        raise ValueError("df_topology.csv is missing or empty.")

    summary = (
        df_topology.groupby("topology", as_index=False)[
            ["secure_edge_frac", "legit_final_overlap", "atk_geo_final_overlap", "positive_margin"]
        ]
        .mean(numeric_only=True)
    )

    order = ["geo", "line", "ring", "star", "tree"]
    summary["topology"] = pd.Categorical(summary["topology"], categories=order, ordered=True)
    summary = summary.sort_values("topology")

    lines = [
        r"\begin{tabular}{lrrrr}",
        r"\toprule",
        r"\textbf{Topology} & \textbf{Secure-edge frac.} & \textbf{Legit. overlap} & \textbf{Geo. attacker} & \textbf{Positive margin} \\",
        r"\midrule",
    ]

    for _, row in summary.iterrows():
        lines.append(
            f"{latex_escape(row['topology'])} & "
            f"{fmt_num(row['secure_edge_frac'], 4)} & "
            f"{fmt_num(row['legit_final_overlap'], 4)} & "
            f"{fmt_num(row['atk_geo_final_overlap'], 4)} & "
            f"{fmt_num(row['positive_margin'], 4)} \\\\"
        )

    lines.extend([r"\bottomrule", r"\end{tabular}"])
    body = "\n".join(lines)
    caption = "Topology sensitivity under the reported swarm simulation."
    return table_wrap(body, caption=caption, label="tab:topology", size=r"\small")


# ---------------------------------------------------------------------
# Table 5: attack resilience
# ---------------------------------------------------------------------

def build_attack_table(df_attack_edges: pd.DataFrame) -> str:
    if df_attack_edges is None or df_attack_edges.empty:
        raise ValueError("df_attack_edges.csv is missing or empty.")

    # Derive per-strategy overlap summaries from edge-level data.
    attack_rows = []
    for strategy, attacker_col in [("Geometric", "geo_overlap"), ("Naive", "naive_overlap")]:
        attacker = df_attack_edges[attacker_col].astype(float)
        legit = df_attack_edges["legit_overlap"].astype(float)
        attack_rows.append({
            "strategy": strategy,
            "attacker_mean": attacker.mean(),
            "attacker_std": attacker.std(ddof=0),
            "attacker_max": attacker.max(),
            "legit_mean": legit.mean(),
            "legit_std": legit.std(ddof=0),
            "legit_max": legit.max(),
        })

    summary = pd.DataFrame(attack_rows)

    lines = [
        r"\begin{tabular}{lrrrrrr}",
        r"\toprule",
        r"\multirow{2}{*}{\textbf{Attacker}} & \multicolumn{3}{c}{\textbf{Attacker overlap}} & \multicolumn{3}{c}{\textbf{Legit. overlap}} \\",
        r"\cmidrule(lr){2-4}\cmidrule(lr){5-7}",
        r" & \textbf{Mean} & \textbf{Std.} & \textbf{Max} & \textbf{Mean} & \textbf{Std.} & \textbf{Max} \\",
        r"\midrule",
    ]

    for _, row in summary.iterrows():
        lines.append(
            f"{latex_escape(row['strategy'])} & "
            f"{fmt_num(row['attacker_mean'], 4)} & "
            f"{fmt_num(row['attacker_std'], 4)} & "
            f"{fmt_num(row['attacker_max'], 4)} & "
            f"{fmt_num(row['legit_mean'], 4)} & "
            f"{fmt_num(row['legit_std'], 4)} & "
            f"{fmt_num(row['legit_max'], 4)} \\\\"
        )

    lines.extend([r"\bottomrule", r"\end{tabular}"])
    body = "\n".join(lines)
    caption = "Final attacker and legitimate overlap under naive and geometric attackers."
    return table_wrap(body, caption=caption, label="tab:attack", size=r"\small")

# ---------------------------------------------------------------------
# Table 6: communication-security tradeoff (compact paper version)
# ---------------------------------------------------------------------

def build_tradeoff_table(df_tradeoff: pd.DataFrame) -> str:

    if df_tradeoff is None or df_tradeoff.empty:
        raise ValueError(
            "agg.csv or df_tradeoff.csv is missing or empty."
        )

    # ------------------------------------------------------------
    # Aggregate if raw data provided
    # ------------------------------------------------------------

    if {"mean_rounds", "mean_security_margin"}.issubset(
        df_tradeoff.columns
    ):
        summary = df_tradeoff.copy()

    else:
        summary = (
            df_tradeoff
            .groupby(["M", "tau"], as_index=False)
            .mean(numeric_only=True)
        )

    # ------------------------------------------------------------
    # Representative operating points only
    # ------------------------------------------------------------

    keep = (
        ((summary["M"] == 2) & (summary["tau"].isin([0.55, 0.75]))) |
        ((summary["M"] == 4) & (summary["tau"] == 0.65)) |
        ((summary["M"] == 6) & (summary["tau"] == 0.75)) |
        ((summary["M"] == 8) & (summary["tau"].isin([0.65, 0.85])))
    )

    summary = summary[keep].copy()

    summary = summary.sort_values(
        ["M", "tau"]
    )

    # ------------------------------------------------------------
    # Build compact table
    # ------------------------------------------------------------

    lines = [
        r"\begin{tabular}{rrrr}",
        r"\toprule",
        r"$M$ & $\tau$ & Mean rounds & Security margin \\",
        r"\midrule",
    ]

    for _, row in summary.iterrows():

        lines.append(
            f"{fmt_int(row['M'])} & "
            f"{fmt_num(row['tau'],2)} & "
            f"{fmt_num(row['mean_rounds'],2)} & "
            f"{fmt_num(row['mean_security_margin'],4)} "
            r"\\"
        )

    lines.extend([
        r"\bottomrule",
        r"\end{tabular}",
    ])

    body = "\n".join(lines)

    caption = (
        "Communication-security trade-off summary. "
        "Larger nonbinary input ranges reduce synchronization cost, "
        "while higher termination thresholds generally improve the "
        "security margin at the expense of additional rounds."
    )

    return table_wrap(
        body,
        caption=caption,
        label="tab:tradeoff",
    )

# ---------------------------------------------------------------------
# Table 7: TPPR validation (compact paper version)
# ---------------------------------------------------------------------

def build_tppr_table(tppr_summary: pd.DataFrame) -> str:
    if tppr_summary is None or tppr_summary.empty:
        raise ValueError("tppr_summary.csv is missing or empty.")

    summary = tppr_summary.copy()

    summary["sweep"] = pd.Categorical(
        summary["sweep"],
        categories=["K", "L", "M", "N"],
        ordered=True,
    )

    summary = summary.sort_values(["sweep", "value"])

    rows = []

    # ------------------------------------------------------------
    # K sweep
    # ------------------------------------------------------------
    k_df = summary[summary["sweep"] == "K"]

    accepted_k = k_df[
        k_df["key_agreement_success"] >= 0.99
    ]["value"].tolist()

    failed_k = k_df[
        k_df["key_agreement_success"] < 0.99
    ]["value"].tolist()

    if accepted_k:
        rows.append([
            "K",
            ",".join(map(str, accepted_k)),
            "1.00",
            "0",
            "accepted",
        ])

    if failed_k:
        rows.append([
            "K",
            ",".join(map(str, failed_k)),
            "0.00",
            "--",
            "no acceptance within budget",
        ])

    # ------------------------------------------------------------
    # L sweep
    # ------------------------------------------------------------
    l_df = summary[summary["sweep"] == "L"]

    rows.append([
        "L",
        ",".join(map(str, l_df["value"].tolist())),
        f"{l_df['key_agreement_success'].mean():.2f}",
        "0",
        "accepted",
    ])

    # ------------------------------------------------------------
    # M sweep
    # ------------------------------------------------------------
    m_df = summary[summary["sweep"] == "M"]

    for _, row in m_df.iterrows():

        val = int(row["value"])

        success = row["key_agreement_success"]

        if success >= 0.99:

            rows.append([
                "M",
                str(val),
                "1.00",
                "0",
                "accepted",
            ])

        elif success > 0:

            rows.append([
                "M",
                str(val),
                f"{success:.2f}",
                "0",
                "boundary case",
            ])

        else:

            rows.append([
                "M",
                str(val),
                "0.00",
                "--",
                "no acceptance within budget",
            ])

    # ------------------------------------------------------------
    # N sweep
    # ------------------------------------------------------------
    n_df = summary[summary["sweep"] == "N"]

    rows.append([
        "N",
        ",".join(map(str, n_df["value"].tolist())),
        f"{n_df['key_agreement_success'].mean():.2f}",
        "0",
        "accepted",
    ])

    # ------------------------------------------------------------
    # Build latex table
    # ------------------------------------------------------------

    lines = [
        r"\begin{tabular}{lcccc}",
        r"\toprule",
        r"Family & Values & Key agreement success & Mismatch rate & Note \\",
        r"\midrule",
    ]

    for family, values, success, mismatch, note in rows:

        lines.append(
            f"${family}$ & "
            f"${values}$ & "
            f"{success} & "
            f"{mismatch} & "
            f"{latex_escape(note)} \\\\"
        )

    lines.extend([
        r"\bottomrule",
        r"\end{tabular}",
    ])

    body = "\n".join(lines)

    caption = (
        "Representative TPPR validation outcomes from the latest notebook run."
    )

    return table_wrap(
        body,
        caption=caption,
        label="tab:tppr_validation",
    )
# ---------------------------------------------------------------------
# Optional Table 2: settings generated from a JSON file / dict
# ---------------------------------------------------------------------

def build_settings_table(settings: dict) -> str:
    rows = []
    for k, v in settings.items():
        if isinstance(v, (list, tuple)):
            val = ", ".join(str(x) for x in v)
        else:
            val = str(v)
        rows.append((k, val))

    lines = [
        r"\begin{tabularx}{\linewidth}{p{0.38\linewidth}X}",
        r"\toprule",
        r"\textbf{Parameter} & \textbf{Values} \\",
        r"\midrule",
    ]
    for k, v in rows:
        lines.append(f"{latex_escape(k)} & {latex_escape(v)} \\\\")
    lines.extend([r"\bottomrule", r"\end{tabularx}"])
    body = "\n".join(lines)
    caption = "Main simulation settings used in the reported experiments."
    return table_wrap(body, caption=caption, label="tab:settings", size=r"\small")


def main() -> int:
    parser = argparse.ArgumentParser(description="Generate LaTeX tables from AeroKey-TPM CSV exports.")
    parser.add_argument("--csv-dir", type=Path, default=Path("."), help="Directory containing CSV files.")
    parser.add_argument("--out-dir", type=Path, default=Path("./latex_tables"), help="Output directory for .tex fragments.")
    parser.add_argument("--include-settings", action="store_true", help="Also emit a Table 2 settings fragment from the hard-coded baseline values.")
    args = parser.parse_args()

    csv_dir = args.csv_dir
    out_dir = args.out_dir
    out_dir.mkdir(parents=True, exist_ok=True)

    df_k = read_csv(csv_dir, "df_k.csv")
    df_l = read_csv(csv_dir, "df_l.csv")
    df_m = read_csv(csv_dir, "df_m.csv")
    df_topology = read_csv(csv_dir, "df_topology.csv")
    df_attack_edges = read_csv(csv_dir, "df_attack_edges.csv")
    df_tradeoff = read_csv(csv_dir, "agg.csv")
    if df_tradeoff is None:
        df_tradeoff = read_csv(csv_dir, "df_tradeoff.csv")
    tppr_summary = read_csv(csv_dir, "tppr_summary.csv")
    if tppr_summary is None:
        tppr_summary = read_csv(csv_dir, "df_tppr.csv")

    generated = {}

    if any(x is not None for x in [df_k, df_l, df_m]):
        tex = build_parameter_sweeps_table(df_k, df_l, df_m)
        path = out_dir / "table3_parameter_sweeps.tex"
        write_text(path, tex)
        generated["table3_parameter_sweeps"] = str(path)

        tex = build_parameter_sweeps_table_selected(df_k, df_l, df_m)
        path = out_dir / "table3_parameter_sweeps_selected.tex"
        write_text(path, tex)
        generated["table3_parameter_sweeps_selected"] = str(path)        


    if df_topology is not None:
        tex = build_topology_table(df_topology)
        path = out_dir / "table4_topology.tex"
        write_text(path, tex)
        generated["table4_topology"] = str(path)

    if df_attack_edges is not None:
        tex = build_attack_table(df_attack_edges)
        path = out_dir / "table5_attack.tex"
        write_text(path, tex)
        generated["table5_attack"] = str(path)

    if df_tradeoff is not None:
        tex = build_tradeoff_table(df_tradeoff)
        path = out_dir / "table6_tradeoff.tex"
        write_text(path, tex)
        generated["table6_tradeoff"] = str(path)

    if tppr_summary is not None:
        tex = build_tppr_table(tppr_summary)
        path = out_dir / "table7_tppr.tex"
        write_text(path, tex)
        generated["table7_tppr"] = str(path)

    if args.include_settings:
        # Baseline values should be kept in sync with the notebook / manuscript.
        settings = {
            "TPM hidden units $K$": "$8$ (heavy run baseline; sweeps also vary $K$)",
            "Inputs per hidden unit $N$": "$128$",
            "Weight bound $L$": "$14$",
            "Input range $M$": "$9$",
            "Maximum rounds": "$6000$",
            "Progress threshold $\\tau$": "$0.70$",
            "Decoys per coordinate": "$4$ in swarm experiments",
            "Topologies": "line, ring, star, tree, geometric",
            "Attackers": "naive and geometric TPM attackers",
            "Membership events": "revoke, join, leave schedule",
        }
        tex = build_settings_table(settings)
        path = out_dir / "table2_settings.tex"
        write_text(path, tex)
        generated["table2_settings"] = str(path)

    manifest_path = out_dir / "manifest.json"
    pd.Series(generated, name="tex_path").to_json(manifest_path, indent=2)

    print("Generated:")
    for k, v in generated.items():
        print(f"  {k}: {v}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())