#!/usr/bin/env python
# coding: utf-8
"""
For each U-line in u_lines.txt, query the CDMS database directly to find
all species with a transition within a velocity window of that frequency.

Usage:
    python3 query_ulines_cdms.py

Reads:  results/seg_223_265GHz/u_lines.txt
Writes: results/seg_223_265GHz/u_lines_cdms.txt
"""

import sqlite3
from pathlib import Path

fname_db   = "/Users/pateln/Documents/spectuner/cdms_sqlite__official-version__2024-01-01.db"
result_dir = Path("results/seg_223_265GHz_rms0.15K")

# The spectrum is already in the rest frame (VLSR correction applied in CASA).
# DV_HALF sets the search window in km/s around each U-line frequency.
DV_HALF = 30.0    # search ±30 km/s

# Filter thresholds applied to every CDMS match:
#   MIN_EINSTEIN_A : minimum Einstein A coefficient (s^-1).
#                    Removes very weak forbidden transitions.
#                    Typical strong mm lines: 1e-4 to 1e-2 s^-1.
#   MAX_ELOW       : maximum lower-state energy (K).
#                    CRL 2688 is a cold CSE; high-Elow lines are unlikely.
#                    ~500 K is generous; lower to 200 K for stricter filtering.
MIN_EINSTEIN_A = 1e-5   # s^-1
MAX_ELOW       = 500.   # K

# -----------------------------------------------------------------------
# Load U-line frequencies from the saved text file
# -----------------------------------------------------------------------
u_line_file = result_dir / "u_lines.txt"
u_freqs = []
with open(u_line_file) as f:
    next(f)  # skip header
    for line in f:
        freq_mhz = float(line.split("\t")[0])
        u_freqs.append(freq_mhz)

print(f"Loaded {len(u_freqs)} U-lines from {u_line_file}")
print(f"CDMS search window: ±{DV_HALF} km/s, A >= {MIN_EINSTEIN_A:.0e} s^-1, Elow <= {MAX_ELOW} K\n")

# -----------------------------------------------------------------------
# Query CDMS for each U-line
# -----------------------------------------------------------------------
con = sqlite3.connect(fname_db)

rows_out = []
for freq_obs in u_freqs:
    # Spectrum is already in the rest frame; search ±DV_HALF km/s directly.
    c = 2.998e5  # km/s
    f_lo = freq_obs * (1.0 - DV_HALF / c)
    f_hi = freq_obs * (1.0 + DV_HALF / c)

    hits = con.execute(
        """SELECT T_Name, T_Frequency, T_EinsteinA, T_EnergyLower
           FROM Transitions
           WHERE T_Frequency BETWEEN ? AND ?
             AND T_EinsteinA >= ?
             AND T_EnergyLower <= ?
           ORDER BY T_EinsteinA DESC""",
        (f_lo, f_hi, MIN_EINSTEIN_A, MAX_ELOW)
    ).fetchall()

    if hits:
        cand_parts = [f"{name} @ {f:.3f} MHz (A={a:.2e} s^-1, Elow={elow:.1f} K)"
                      for name, f, a, elow in hits]
        cand_str = " | ".join(cand_parts)
    else:
        cand_str = "(no CDMS match above intensity threshold)"

    print(f"{freq_obs:>14.3f} MHz  {freq_obs/1e3:>8.4f} GHz")
    for name, f, a, elow in hits:
        print(f"    {name:<30s}  f={f:.3f} MHz  A={a:.2e} s^-1  Elow={elow:.1f} K")
    if not hits:
        print(f"    (no CDMS match)")
    print()
    rows_out.append(f"{freq_obs:.3f}\t{freq_obs/1e3:.4f}\t{cand_str}")

con.close()

# -----------------------------------------------------------------------
# Save results
# -----------------------------------------------------------------------
out_file = result_dir / "u_lines_cdms.txt"
with open(out_file, "w") as f:
    f.write("freq_MHz\tfreq_GHz\tCDMS_candidates\n")
    f.write("\n".join(rows_out) + "\n")
print(f"Saved to: {out_file}")
