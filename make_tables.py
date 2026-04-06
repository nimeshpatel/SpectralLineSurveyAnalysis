#!/usr/bin/env python
# coding: utf-8
"""
Generate LaTeX tables from a completed spectuner run.

  Table A  — Detected molecules: name, fitted parameters, number of transitions
  Table B  — All identified lines: frequency, molecule, quantum numbers
  Table C  — Unidentified (U) lines with CDMS candidates

Usage:
    python3 make_tables.py

Output files (in result_dir):
    table_A_molecules.tex
    table_B_lines.tex
    table_C_ulines.tex
    u_lines_cdms_readable.txt   (reformatted version of u_lines_cdms.txt)
"""

import re
import sqlite3
from pathlib import Path

import numpy as np
import spectuner

# ── Configuration ──────────────────────────────────────────────────────────────
result_dir = Path("results/seg_223_265GHz_rms0.15K")
fname_db   = "/Users/pateln/Documents/spectuner/cdms_sqlite__official-version__2024-01-01.db"

# ── CDMS name → LaTeX formula mapping ─────────────────────────────────────────
# Strip vibrational suffix (e.g. ";v=0;") before lookup.
# Add entries here for any species not yet covered.
CDMS_TO_LATEX = {
    "CO":               r"CO",
    "C-13-O":           r"$^{13}$CO",
    "CO-17":            r"C$^{17}$O",
    "CO-18":            r"C$^{18}$O",
    "CN":               r"CN",
    "C-13-N":           r"$^{13}$CN",
    "CS":               r"CS",
    "CS-33":            r"C$^{33}$S",
    "CS-34":            r"C$^{34}$S",
    "C-13-S":           r"$^{13}$CS",
    "C-13-S-33":        r"$^{13}$C$^{33}$S",
    "SiO":              r"SiO",
    "Si-29-O":          r"$^{29}$SiO",
    "SiO-17":           r"Si$^{17}$O",
    "SiS":              r"SiS",
    "Si-29-S":          r"$^{29}$SiS",
    "SiS-34":           r"Si$^{34}$S",
    "SiS-36":           r"Si$^{36}$S",
    "Si-29-S-33":       r"$^{29}$Si$^{33}$S",
    "Si-29-S-34":       r"$^{29}$Si$^{34}$S",
    "Si-30-S":          r"$^{30}$SiS",
    "SiCC":             r"SiC$_2$",
    "Si-29-CC":         r"$^{29}$SiC$_2$",
    "SiC-13-C":         r"Si$^{13}$CC",
    "Si-30-CC":         r"$^{30}$SiC$_2$",
    "CCH":              r"CCH",
    "C-13-CCH":         r"$^{13}$CCH",
    "C-13-C5H":         r"$^{13}$CC$_4$H",
    "C3H":              r"l-C$_3$H",
    "c-C3H":            r"c-C$_3$H",
    "c-C3H2":           r"c-C$_3$H$_2$",
    "C-13-CCCH":        r"C$^{13}$CCCH",
    "CCCCH":            r"C$_4$H",
    "C5H":              r"l-C$_5$H",
    "C6H":              r"C$_6$H",
    "CCS":              r"C$_2$S",
    "CCCS":             r"C$_3$S",
    "CCCS-34":          r"C$_3$$^{34}$S",
    "CCCN":             r"C$_3$N",
    "CC-13-CN":         r"CC$^{13}$CN",
    "CC-13-CH":         r"CC$^{13}$CH",
    "CCC-13-H":         r"CCC$^{13}$H",
    "CCC-13-N":         r"CCC$^{13}$N",
    "C2C-13-C3H":       r"C$_2$$^{13}$CC$_2$H",
    "C3C-13-C2H":       r"C$_3$$^{13}$CCH",
    "C4C-13-CH":        r"C$_4$$^{13}$CH",
    "C5C-13-H":         r"C$_5$$^{13}$CH",
    "C-13-CCS-34":      r"$^{13}$CC$^{34}$S",
    "CH3CN":            r"CH$_3$CN",
    "CH3C-13-N":        r"CH$_3$$^{13}$CN",
    "C-13-H3CN":        r"$^{13}$CH$_3$CN",
    "CH3CN-15":         r"CH$_3$C$^{15}$N",
    "CH2DCN":           r"CH$_2$DCN",
    "CHD2CN":           r"CHD$_2$CN",
    "HCN":              r"HCN",
    "HC-13-N":          r"H$^{13}$CN",
    "HCN-15":           r"HC$^{15}$N",
    "HC-13-N-15":       r"H$^{13}$C$^{15}$N",
    "HNC":              r"HNC",
    "HNC-13":           r"HN$^{13}$C",
    "DNC":              r"DNC",
    "HCCCN":            r"HC$_3$N",
    "HC-13-CCN":        r"H$^{13}$CCCN",
    "HCC-13-CN":        r"HC$^{13}$CCN",
    "HCCC-13-N":        r"HCC$^{13}$CN",
    "HC-13-C-13-CN":    r"H$^{13}$C$^{13}$CCN",
    "HCC-13-CCCN":      r"HCC$^{13}$CCCN",
    "HCCCCC-13-N":      r"HCCCCC$^{13}$N",
    "HCCCN-15":         r"HC$_3$$^{15}$N",
    "DCCC-13-N":        r"DCCC$^{13}$N",
    "HCCCCCN":          r"HC$_5$N",
    "HC-13-CCCCN":      r"H$^{13}$CC$_4$N",
    "HCCCCCCCN":        r"HC$_7$N",
    "HCCCCCCC-13-N":    r"HCCCCCCC$^{13}$N",
    "H2CO":             r"H$_2$CO",
    "H2CO-18":          r"H$_2$C$^{18}$O",
    "H2CS":             r"H$_2$CS",
    "H2CS-34":          r"H$_2$C$^{34}$S",
    "H2CS-36":          r"H$_2$C$^{36}$S",
    "H2C-13-S":         r"H$_2$$^{13}$CS",
    "H2C-13-S-34":      r"H$_2$$^{13}$C$^{34}$S",
    "HDCO":             r"HDCO",
    "HDCO-18":          r"HDC$^{18}$O",
    "HDC-13-O":         r"HD$^{13}$CO",
    "HDCS":             r"HDCS",
    "D2CO":             r"D$_2$CO",
    "D2CS":             r"D$_2$CS",
    "HCO+":             r"HCO$^+$",
    "HCO":              r"HCO",
    "HCP":              r"HCP",
    "CP":               r"CP",
    "PN":               r"PN",
    "NS":               r"NS",
    "N-15-S-34":        r"$^{15}$N$^{34}$S",
    "NS-33":            r"N$^{33}$S",
    "NaCN,NaNC":        r"NaCN/NaNC",
    "NaC-13-N,NaNC-13": r"Na$^{13}$CN/NaN$^{13}$C",
    "NaCl":             r"NaCl",
    "NaCl-35":          r"Na$^{35}$Cl",
    "NaCl-36":          r"Na$^{36}$Cl",
    "NaCl-37":          r"Na$^{37}$Cl",
    "MgNC":             r"MgNC",
    "AlF":              r"AlF",
    "AlCl-35":          r"Al$^{35}$Cl",
    "AlCl-37":          r"Al$^{37}$Cl",
    "Al-26-Cl-35":      r"$^{26}$Al$^{35}$Cl",
    "c-C-13-C2H2":      r"c-$^{13}$CC$_2$H$_2$",
    "c-C-13-CCH":       r"c-$^{13}$CCCH",
    "c-C3D2":           r"c-C$_3$D$_2$",
    "c-C3D":            r"c-C$_3$D",
    "c-C3HD":           r"c-C$_3$HD",
    "c-CC-13-CHD":      r"c-C$^{13}$CCHD",
    "c-CCC-13-H2":      r"c-CC$^{13}$CH$_2$",
    "C5D":              r"C$_5$D",
    "C6D":              r"C$_6$D",
    "DCCCCCN":          r"DC$_5$N",
    "DCCCN":            r"DC$_3$N",
}


def cdms_to_latex(cdms_name):
    """Convert a CDMS name (with optional vibrational suffix) to LaTeX."""
    # Strip vibrational suffix like ;v=0; or ;v7=1; etc.
    base = re.sub(r';.*', '', cdms_name).strip()
    return CDMS_TO_LATEX.get(base, r"\texttt{" + base.replace("_", r"\_") + "}")


def parse_qn_string(qn_str):
    """Extract compact quantum number notation from a CDMS quantum number string."""
    if qn_str is None:
        return "?"
    # Extract key=value pairs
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
        return "—", "—"
    _, qn_up, qn_lo = rows[0]
    return parse_qn_string(qn_up), parse_qn_string(qn_lo)


def vib_label(cdms_name):
    """Extract vibrational state label, e.g. v=0, v7=1."""
    m = re.search(r';(.*?);', cdms_name)
    if m:
        s = m.group(1).strip()
        return s if s else "v=0"
    return ""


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
print("Building Table A (molecules)...")

lines_A = []
lines_A.append(r"\begin{table*}")
lines_A.append(r"\centering")
lines_A.append(r"\caption{Molecules and isotopologues detected toward CRL\,2688 "
               r"by \textsc{Spectuner}. "
               r"$\theta$ = source angular diameter (arcsec); "
               r"$T_\mathrm{ex}$ = excitation temperature (K); "
               r"$N_\mathrm{tot}$ = column density (cm$^{-2}$); "
               r"$\Delta v$ = line width (km\,s$^{-1}$); "
               r"$v_\mathrm{off}$ = velocity offset from rest frame (km\,s$^{-1}$); "
               r"$N_\mathrm{tp}$ = number of matched transitions.}")
lines_A.append(r"\label{tab:molecules}")
lines_A.append(r"\begin{tabular}{lrrrrrrr}")
lines_A.append(r"\hline\hline")
lines_A.append(r"Species & $\theta$ & $T_\mathrm{ex}$ & $\log N_\mathrm{tot}$ & "
               r"$\Delta v$ & $v_\mathrm{off}$ & $N_\mathrm{tp}$ & Score \\")
lines_A.append(r" & (arcsec) & (K) & (cm$^{-2}$) & (km\,s$^{-1}$) & (km\,s$^{-1}$) & & \\")
lines_A.append(r"\hline")

df_sorted = df_mol.sort_values("name")
for _, row in df_sorted.iterrows():
    latex_name = cdms_to_latex(row["name"])
    theta      = f"{row['theta']:.1f}"
    Tex        = f"{row['T_ex']:.0f}"
    logN       = f"{np.log10(row['N_tot']):.2f}" if row["N_tot"] > 0 else "—"
    dv         = f"{row['delta_v']:.2f}"
    voff       = f"{row['v_offset']:.2f}"
    ntp        = str(int(row["num_tp"]))
    score      = f"{row['score']:.3f}"
    lines_A.append(
        rf"{latex_name} & {theta} & {Tex} & {logN} & {dv} & {voff} & {ntp} & {score} \\"
    )

lines_A.append(r"\hline")
lines_A.append(r"\end{tabular}")
lines_A.append(r"\end{table*}")

out_A = result_dir / "table_A_molecules.tex"
out_A.write_text("\n".join(lines_A) + "\n")
print(f"  Saved: {out_A}  ({len(df_sorted)} rows)")


# ══════════════════════════════════════════════════════════════════════════════
# TABLE B — Identified lines
# ══════════════════════════════════════════════════════════════════════════════
print("Building Table B (identified lines)...")

# Collect identified lines
id_lines = []
for freq, names in zip(line_table.freq, line_table.name):
    if names is None:
        continue
    id_lines.append((float(freq), names))

# Sort by frequency
id_lines.sort(key=lambda x: x[0])

lines_B = []
lines_B.append(r"\begin{longtable}{lllrr}")
lines_B.append(r"\caption{Identified spectral lines toward CRL\,2688. "
               r"Blended lines (multiple species contributing) are marked with $^\dagger$.}"
               r"\label{tab:lines}\\")
lines_B.append(r"\hline\hline")
lines_B.append(r"Frequency & Species & Vib. state & Upper QN & Lower QN \\")
lines_B.append(r"(GHz) & & & & \\")
lines_B.append(r"\hline")
lines_B.append(r"\endfirsthead")
lines_B.append(r"\hline\hline")
lines_B.append(r"Frequency & Species & Vib. state & Upper QN & Lower QN \\")
lines_B.append(r"(GHz) & & & & \\")
lines_B.append(r"\hline")
lines_B.append(r"\endhead")
lines_B.append(r"\hline")
lines_B.append(r"\endfoot")

for freq, names in id_lines:
    freq_ghz  = f"{freq/1e3:.5f}"
    is_blend  = len(names) > 1
    blend_mark = r"$^\dagger$" if is_blend else ""
    for sp_name in names:
        latex_name = cdms_to_latex(sp_name)
        vib        = vib_label(sp_name)
        qn_up, qn_lo = get_quantum_numbers(con, sp_name, freq)
        lines_B.append(
            rf"{freq_ghz}{blend_mark} & {latex_name} & {vib} & {qn_up} & {qn_lo} \\"
        )
        blend_mark = ""   # only mark frequency once per blend group
        freq_ghz   = ""   # only print frequency once per blend group

lines_B.append(r"\end{longtable}")

out_B = result_dir / "table_B_lines.tex"
out_B.write_text("\n".join(lines_B) + "\n")
print(f"  Saved: {out_B}  ({len(id_lines)} lines)")


# ══════════════════════════════════════════════════════════════════════════════
# TABLE C — Unidentified (U) lines
# ══════════════════════════════════════════════════════════════════════════════
print("Building Table C (U-lines)...")

# Parse u_lines_cdms.txt
u_cdms_file = result_dir / "u_lines_cdms.txt"
u_data = {}   # freq_str -> list of candidate strings
if u_cdms_file.exists():
    with open(u_cdms_file) as f:
        next(f)  # header
        for line in f:
            parts = line.rstrip("\n").split("\t")
            if len(parts) < 3:
                continue
            freq_mhz = parts[0]
            candidates_raw = parts[2]
            # Each candidate is separated by " | "
            cands = [c.strip() for c in candidates_raw.split(" | ")
                     if c.strip() and "no CDMS match" not in c]
            u_data[freq_mhz] = cands

# Write readable version of u_lines_cdms.txt
readable_file = result_dir / "u_lines_cdms_readable.txt"
with open(readable_file, "w") as f:
    for freq_mhz, cands in u_data.items():
        freq_ghz = float(freq_mhz) / 1e3
        f.write(f"\n{float(freq_mhz):.3f} MHz  ({freq_ghz:.5f} GHz)\n")
        if cands:
            for c in cands:
                f.write(f"    {c}\n")
        else:
            f.write("    (no CDMS match above threshold)\n")
print(f"  Saved readable U-line list: {readable_file}")

# LaTeX table — one row per U-line; CDMS candidates in notes column
u_freqs = res.get_unknown_lines()

lines_C = []
lines_C.append(r"\begin{longtable}{lp{10cm}}")
lines_C.append(r"\caption{Unidentified (U) lines detected toward CRL\,2688. "
               r"CDMS candidates (Einstein~$A \geq 10^{-5}$\,s$^{-1}$, "
               r"$E_\mathrm{low} \leq 500$\,K) are listed where available.}"
               r"\label{tab:ulines}\\")
lines_C.append(r"\hline\hline")
lines_C.append(r"Frequency (GHz) & CDMS candidates \\")
lines_C.append(r"\hline")
lines_C.append(r"\endfirsthead")
lines_C.append(r"\hline\hline")
lines_C.append(r"Frequency (GHz) & CDMS candidates \\")
lines_C.append(r"\hline")
lines_C.append(r"\endhead")
lines_C.append(r"\hline")
lines_C.append(r"\endfoot")

for freq in sorted(u_freqs):
    freq_str  = f"{float(freq)/1e3:.5f}"
    freq_key  = f"{float(freq):.3f}"
    cands     = u_data.get(freq_key, [])
    if cands:
        # Use just species names (strip frequency/A/Elow detail for table brevity)
        names_only = []
        for c in cands:
            m = re.match(r"^([^\s@]+)", c)
            if m:
                names_only.append(r"\texttt{" + m.group(1).replace("_", r"\_") + "}")
        cand_str = ", ".join(names_only) if names_only else "—"
    else:
        cand_str = "—"
    lines_C.append(rf"{freq_str} & {cand_str} \\")

lines_C.append(r"\end{longtable}")

out_C = result_dir / "table_C_ulines.tex"
out_C.write_text("\n".join(lines_C) + "\n")
print(f"  Saved: {out_C}  ({len(u_freqs)} U-lines)")

con.close()
print("\nDone. Files written to", result_dir)
print("  table_A_molecules.tex")
print("  table_B_lines.tex")
print("  table_C_ulines.tex")
print("  u_lines_cdms_readable.txt")
