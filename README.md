# SpectralLineSurveyAnalysis

Python scripts for automated spectral line identification and analysis of the
CRL 2688 (Egg Nebula) SMA spectral line survey (224–266 GHz).

## Dependencies

- [spectuner](https://github.com/yqiuu/spectuner) — automated line identification framework
- CDMS SQLite database: `cdms_sqlite__official-version__2024-01-01.db`
  (download from [CDMS](https://cdms.astro.uni-koeln.de/))
- Python packages: `numpy`, `matplotlib`, `scipy`, `h5py`, `pandas`

## Scripts

| Script | Description |
|---|---|
| `lineID.py` | Main pipeline: load spectrum, detect peaks, run spectuner identification, save results and PDFs |
| `query_ulines.py` | Extract unidentified (U) line frequencies from a completed run |
| `query_ulines_cdms.py` | Search the CDMS database for candidates near each U-line |
| `make_tables_csv.py` | Export results to CSV (Google Sheets / Excel compatible) |
| `make_tables.py` | Export results to LaTeX tables |
| `cdms_name_mapping.md` | Reference table mapping LaTeX molecule names to CDMS database name strings |

## Usage

```bash
# 1. Run line identification (edit paths and parameters inside the script first)
python3 lineID.py

# 2. Query U-lines against existing identifications
python3 query_ulines.py

# 3. Search CDMS for U-line candidates
python3 query_ulines_cdms.py

# 4. Export results to CSV tables
python3 make_tables_csv.py
```

Results are saved to a directory named after the frequency range and RMS noise
threshold, e.g. `results/seg_223_265GHz_rms0.15K/`.

## Reference

Spectuner is described in:
> Qiu et al. 2025, ApJS, 277, 21
> [doi:10.3847/1538-4365/adaeba](https://doi.org/10.3847/1538-4365/adaeba)
