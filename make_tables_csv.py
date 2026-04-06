#!/usr/bin/env python
# coding: utf-8
"""
Export spectuner results to CSV files (open directly in Google Sheets or Excel).

Output files (in result_dir):
    table_A_molecules.csv   — detected molecules with fitted parameters
    table_B_lines.csv       — all identified lines with quantum numbers
    table_C_ulines.csv      — unidentified lines with CDMS candidates

Usage:
    python3 make_tables_csv.py
"""

import re
import csv
import sqlite3
from pathlib import Path

import numpy as np
import spectuner

# ── Configuration ──────────────────────────────────────────────────────────────
result_dir = Path("results/seg_223_265GHz_rms0.15K")
fname_db   = "/Users/pateln/Documents/spectuner/cdms_sqlite__official-version__2024-01-01.db"


def vib_label(cdms_name):
    """Extract vibrational state label, e.g. v=0, v7=1."""
    m = re.search(r';(.*?);', cdms_name)
    return m.group(1).strip() if m else ""


def parse_qn_string(qn_str):
    """Extract compact quantum number notation from a CDMS quantum number string."""
    if not qn_str:
        return ""
    pairs = re.findall(r'(\w+)\s*=\s*([\d.+-]+)', qn_str)
    d = {k: v for k, v in pairs}
    parts = []
    for key in ["J", "N", "Ka", "Kc", "F", "v", "v7", "v11"]:
        if key in d:
            parts.append(f"{key}={d[key]}")
    return ", ".join(parts) if parts else qn_str.strip()


def get_quantum_numbers(con, species_name, freq_mhz, tol_mhz=2.0):
    """Look up quantum numbers in CDMS for a given species and frequency."""
    rows = con.execute(
        """SELECT T_Frequency, T_UpperStateQuantumNumbers, T_LowerStateQuantumNumbers
           FROM Transitions
           WHERE T_Name = ? AND T_Frequency BETWEEN ? AND ?
           ORDER BY ABS(T_Frequency - ?) LIMIT 1""",
        (species_name, freq_mhz - tol_mhz, freq_mhz + tol_mhz, freq_mhz)
    ).fetchall()
    if not rows:
        return "", ""
    _, qn_up, qn_lo = rows[0]
    return parse_qn_string(qn_up), parse_qn_string(qn_lo)


# ── Load results ───────────────────────────────────────────────────────────────
print("Loading results...")
result_mgr = spectuner.ResultManager(result_dir)
res        = result_mgr.load_ident_result("combine", "combine")
df_mol     = res.derive_df_mol()
line_table = res.line_table
con        = sqlite3.connect(fname_db)


# ══════════════════════════════════════════════════════════════════════════════
# TABLE A — Detected molecules
# ══════════════════════════════════════════════════════════════════════════════
print("Writing Table A (molecules)...")

out_A = result_dir / "table_A_molecules.csv"
with open(out_A, "w", newline="") as f:
    w = csv.writer(f)
    w.writerow([
        "Species (CDMS name)", "Vib. state",
        "theta (arcsec)", "T_ex (K)", "log10 N_tot (cm-2)",
        "N_tot (cm-2)", "delta_v (km/s)", "v_offset (km/s)",
        "N_transitions", "score", "t1_score", "t2_score", "t3_score"
    ])
    for _, row in df_mol.sort_values("name").iterrows():
        base = re.sub(r';.*', '', row["name"]).strip()
        vib  = vib_label(row["name"])
        logN = f"{np.log10(row['N_tot']):.3f}" if row["N_tot"] > 0 else ""
        w.writerow([
            base, vib,
            f"{row['theta']:.2f}",
            f"{row['T_ex']:.1f}",
            logN,
            f"{row['N_tot']:.3e}",
            f"{row['delta_v']:.3f}",
            f"{row['v_offset']:.3f}",
            int(row["num_tp"]),
            f"{row['score']:.4f}",
            f"{row['t1_score']:.4f}",
            f"{row['t2_score']:.4f}",
            f"{row['t3_score']:.4f}",
        ])

print(f"  Saved: {out_A}  ({len(df_mol)} rows)")


# ══════════════════════════════════════════════════════════════════════════════
# TABLE B — Identified lines
# ══════════════════════════════════════════════════════════════════════════════
print("Writing Table B (identified lines)...")

id_lines = sorted(
    [(float(freq), names)
     for freq, names in zip(line_table.freq, line_table.name)
     if names is not None],
    key=lambda x: x[0]
)

out_B = result_dir / "table_B_lines.csv"
with open(out_B, "w", newline="") as f:
    w = csv.writer(f)
    w.writerow([
        "Freq (MHz)", "Freq (GHz)", "Species (CDMS name)", "Vib. state",
        "Upper QN", "Lower QN", "Blended"
    ])
    for freq, names in id_lines:
        is_blend = len(names) > 1
        for sp_name in names:
            base = re.sub(r';.*', '', sp_name).strip()
            vib  = vib_label(sp_name)
            qn_up, qn_lo = get_quantum_numbers(con, sp_name, freq)
            w.writerow([
                f"{freq:.3f}",
                f"{freq/1e3:.5f}",
                base, vib,
                qn_up, qn_lo,
                "yes" if is_blend else "no"
            ])

print(f"  Saved: {out_B}  ({len(id_lines)} lines)")


# ══════════════════════════════════════════════════════════════════════════════
# TABLE C — Unidentified (U) lines
# ══════════════════════════════════════════════════════════════════════════════
print("Writing Table C (U-lines)...")

# Parse u_lines_cdms.txt
u_cdms_file = result_dir / "u_lines_cdms.txt"
u_data = {}
if u_cdms_file.exists():
    with open(u_cdms_file) as f:
        next(f)  # skip header
        for line in f:
            parts = line.rstrip("\n").split("\t")
            if len(parts) < 3:
                continue
            freq_key = parts[0]
            cands_raw = parts[2]
            cands = [c.strip() for c in cands_raw.split(" | ")
                     if c.strip() and "no CDMS match" not in c]
            u_data[freq_key] = cands
else:
    print("  WARNING: u_lines_cdms.txt not found — run query_ulines_cdms.py first")

u_freqs = res.get_unknown_lines()

out_C = result_dir / "table_C_ulines.csv"
with open(out_C, "w", newline="") as f:
    w = csv.writer(f)
    w.writerow([
        "Freq (MHz)", "Freq (GHz)",
        "CDMS candidate 1", "CDMS candidate 2", "CDMS candidate 3",
        "CDMS candidate 4", "CDMS candidate 5", "Additional candidates"
    ])
    for freq in sorted(u_freqs):
        freq_key = f"{float(freq):.3f}"
        cands = u_data.get(freq_key, [])
        # Split candidate string into name + details
        cand_names = []
        for c in cands:
            m = re.match(r'^(\S+)\s*@\s*([\d.]+)\s*MHz\s*\((.*)\)', c)
            if m:
                cand_names.append(f"{m.group(1)}  {m.group(2)} MHz  {m.group(3)}")
            else:
                cand_names.append(c)
        # First 5 candidates get their own column; rest go in "Additional"
        row = [f"{float(freq):.3f}", f"{float(freq)/1e3:.5f}"]
        row += cand_names[:5]
        row += [""] * (5 - len(cand_names[:5]))   # pad to 5 columns
        row.append("; ".join(cand_names[5:]) if len(cand_names) > 5 else "")
        w.writerow(row)

print(f"  Saved: {out_C}  ({len(u_freqs)} U-lines)")

con.close()
print("\nDone. Open these files in Google Sheets (File > Import > Upload):")
print(f"  {out_A}")
print(f"  {out_B}")
print(f"  {out_C}")
