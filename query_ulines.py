#!/usr/bin/env python
# coding: utf-8
"""
Query U-lines (unidentified peaks) from a completed spectuner run.

Usage:
    python3 query_ulines.py

Reads the combine-phase result from result_dir, prints a table of
unidentified line frequencies, and for each one searches the single-phase
fitting results to find any already-fitted species with a nearby transition.
Saves the table to <result_dir>/u_lines.txt.
"""

from pathlib import Path
import spectuner

result_dir = Path("results/seg_223_265GHz_rms0.15K")

result_mgr = spectuner.ResultManager(result_dir)

try:
    res = result_mgr.load_ident_result("combine", "combine")
except ValueError:
    print("No combine-phase result found in", result_dir)
    raise SystemExit(1)

u_freqs = res.get_unknown_lines()
print(f"U-lines: {len(u_freqs)} unidentified peaks in {result_dir}\n")
print(f"{'Freq (MHz)':>14}  {'Freq (GHz)':>10}  Candidates from single-phase fits")
print("-" * 80)

rows = []
for freq in u_freqs:
    candidates = result_mgr.query_line(freq, target="single")
    cand_str = ", ".join(candidates) if candidates else "(none in current species list)"
    print(f"{freq:>14.3f}  {freq/1e3:>10.4f}  {cand_str}")
    rows.append(f"{freq:.3f}\t{freq/1e3:.4f}\t{cand_str}")

u_line_file = result_dir / "u_lines.txt"
with open(u_line_file, "w") as f:
    f.write("freq_MHz\tfreq_GHz\tcandidates\n")
    f.write("\n".join(rows) + "\n")
print(f"\nSaved to: {u_line_file}")
