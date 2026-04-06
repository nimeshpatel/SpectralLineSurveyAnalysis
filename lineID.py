#!/usr/bin/env python
# coding: utf-8

import math
import subprocess
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages

import spectuner
from spectuner.preprocess import load_preprocess, get_freq_data, get_T_data


def paginated_spectral_plot(config, output_pdf, freq_per_row=1000., rows_per_page=3,
                            peak_freqs=None, ident_result=None):
    """Save a paginated SpectralPlot to a PDF and open it.

    Args:
        config: spectuner Config object.
        output_pdf: Path where the PDF will be written.
        freq_per_row: MHz shown per row (default 1000 = 1 GHz).
        rows_per_page: Number of rows per page (default 3).
        peak_freqs: If given, overlay vertical lines at these frequencies.
        ident_result: If given, overlay the identification result on each page.
    """
    obs_data = load_preprocess(config["obs_info"], clip=False)
    full_freq_data = get_freq_data(obs_data)
    full_T_data = get_T_data(obs_data)
    noise = np.mean([item["noise"] for item in config["obs_info"]])

    freq_min = min(f[0] for f in full_freq_data)
    freq_max = max(f[-1] for f in full_freq_data)
    page_width = rows_per_page * freq_per_row
    n_pages = math.ceil((freq_max - freq_min) / page_width)

    output_pdf = Path(output_pdf)
    print(f"  Saving {n_pages} pages to {output_pdf} ...")

    with PdfPages(output_pdf) as pdf:
        for page in range(n_pages):
            f_start = freq_min + page * page_width
            f_end = min(f_start + page_width, freq_max)

            # Subset spectrum to this page's frequency range
            freq_page, T_page = [], []
            for f, T in zip(full_freq_data, full_T_data):
                mask = (f >= f_start) & (f <= f_end)
                if mask.any():
                    freq_page.append(f[mask])
                    T_page.append(T[mask])

            if not freq_page:
                continue

            plot = spectuner.SpectralPlot(
                freq_data=freq_page, freq_per_row=freq_per_row,
            )
            plot.plot_spec(freq_page, T_page, color="k")
            plot.set_ylim(-10. * noise, 100. * noise)
            for ax in plot.axes:
                ax.set_xlabel("Frequency [MHz]")
                ax.set_ylabel("Intensity [K]")

            if peak_freqs is not None:
                page_peaks = peak_freqs[(peak_freqs >= f_start) & (peak_freqs <= f_end)]
                if len(page_peaks):
                    plot.vlines(page_peaks, alpha=0.7)

            if ident_result is not None:
                plot.plot_ident_result(ident_result, kwargs_spec={"color": "r"})
                plot.plot_unknown_lines(ident_result)

            plt.suptitle(
                f"Page {page + 1}/{n_pages}:  "
                f"{f_start/1e3:.1f}–{f_end/1e3:.1f} GHz"
            )
            plt.subplots_adjust(top=0.93, bottom=0.08, hspace=0.7)
            pdf.savefig(plt.gcf())
            plt.close()

    print(f"  PDF saved: {output_pdf}")
    subprocess.Popen(["open", str(output_pdf)])



fname_spec = "/Users/pateln/Documents/spectuner/crl2688SMAsurvey.txt"
fname_db = "/Users/pateln/Documents/spectuner/cdms_sqlite__official-version__2024-01-01.db"


# Load and preprocess spectrum
print("Loading spectrum...")
spec = np.loadtxt(fname_spec)
# Convert GHz to MHz
spec[:, 0] *= 1e3

# There is an issue in the data that the frequency is not strictly increasing
# We use the following trick to ensure that the frequency is strictly increasing
inds = np.append(0, np.where(np.diff(spec[:, 0]) > 0)[0] + 1)
spec = spec[inds]

# For speed reason, we only use a small window of the spectrum
lower = 223974
upper = 265969
spec = spec[(spec[:, 0] >= lower) & (spec[:, 0] < upper)]
print(f"Spectrum loaded: {len(spec)} channels, {lower/1e3:.1f}–{upper/1e3:.1f} GHz")


if __name__ == "__main__":
    # Build config
    print("\nStep 1: Building configuration...")
    config = spectuner.load_default_config()

    # Set the path to the spectroscopic database
    config.set_fname_db(fname_db=fname_db)

    # Relax the combine-phase identification criteria.
    # The default t3_score requires 3+ detected transitions per species, which
    # fails for most molecules in a narrow frequency window. t1_score: 0.0
    # requires only 1 transition, making the combine phase viable for narrow bands.
    config["identify"]["criteria"] = {"score": 0.8, "t1_score": 0.0}

    # Set spectral windows.
    # beam_info is (BMAJ, BMIN) in degrees for an interferometer
    bmaj = 1.8 / 3600  # 1.8 arcsec in degrees
    bmin = 1.4 / 3600  # 1.4 arcsec in degrees
    config.append_spectral_window(
        spec=spec,
        beam_info=(bmaj, bmin),
        noise=0.15,  # K
    )
    config.set_peak_manager(
        noise_factor=4.
    )

    # Results directory is named after the frequency range so successive
    # segment runs never overwrite each other.
    noise = config["obs_info"][0]["noise"]
    result_dir = Path(f"results/seg_{lower//1000}_{upper//1000}GHz_rms{noise:.2f}K")
    result_dir.mkdir(parents=True, exist_ok=True)
    print(f"Results will be saved to: {result_dir}")

    # Detect peaks and show spectrum
    print("\nStep 2: Detecting peaks...")
    peak_manager = spectuner.PeakManager.from_config(config)
    print(f"Found {len(peak_manager.freqs_peak)} peaks above S/N threshold.")
    paginated_spectral_plot(config, result_dir / "peak_detection.pdf",
                            peak_freqs=peak_manager.freqs_peak)

    # Configure species and optimizer
    print("\nStep 3: Configuring species and optimizer...")
    config.set_ident_species(species=[
        # CO isotopologues
        "CO", "C-13-O", "CO-17", "CO-18",
        # CN
        "CN", "C-13-N",
        # CS
        "CS", "CS-33", "CS-34",
        # SiO
        "SiO", "Si-29-O",
        # SiS
        "SiS", "Si-29-S", "SiS-34",
        # SiC2 (cyclic c-SiC2)
        "SiCC", "Si-29-CC", "SiC-13-C",
        # CCH (ethynyl) and 13C isotopologue
        "CCH", "C-13-CCH",
        # C3H (l-C3H and c-C3H) and c-C3H2
        # NOTE: C^13CCCH from your list is ambiguous; "C-13-CCCH" = l-C3H with 13C on C1
        "C3H", "c-C3H", "c-C3H2", "C-13-CCCH",
        # C4H, l-C5H, C6H
        "CCCCH", "C5H", "C6H",
        # Carbon-chain molecules with S and N
        "CCS", "CCCS", "CCCN",
        # CH3CN
        "CH3CN", "CH3C-13-N",
        # HCN isotopologues
        "HCN", "HC-13-N", "HCN-15", "HC-13-N-15",
        # HNC
        "HNC", "HNC-13",
        # HC3N and 13C isotopologues (13C on C1, C2, C3 respectively)
        "HCCCN", "HC-13-CCN", "HCC-13-CN", "HCCC-13-N",
        # HC5N, HC7N, and 13C isotopologue of HC5N
        "HCCCCCN", "HCCCCCCCN", "HC-13-CCCCN",
        # Formaldehyde and thioformaldehyde
        "H2CO", "H2CO-18", "H2CS",
        # HCO+ and HCO
        "HCO+", "HCO",
        # Phosphorus-bearing molecules
        "HCP", "CP", "PN", "NS",
        # Metal-bearing molecules
        # NOTE: 26MgNC was not found in the CDMS database
        "NaCN,NaNC", "NaCl", "MgNC", "AlF", "AlCl-35",
    ])

    # Set optimizer
    config.set_optimizer(method="pso", n_trial=3)

    # Set source size bound to 5 to 200 arcsec
    config.set_param_info("theta", is_log=False, bound=(5., 200.))
    # Set temperature bound to 10 to 400 K
    config.set_param_info("T_ex", is_log=False, bound=(10., 400.))
    # Set column density bound to 10^12 to 10^20 cm^-2
    config.set_param_info("N_tot", is_log=True, bound=(12., 20.))
    # Set velocity width bound: log10 scale, 0.0 to 1.5 = 1 to ~31.6 km/s (per paper Table 1)
    config.set_param_info("delta_v", is_log=True, bound=(0., 1.5))
    # Set velocity offset bound to -12 to 12 km/s
    config.set_param_info("v_offset", is_log=False, bound=(-12., 12.))

    # Set the number of processes
    config.set_n_process(n_process=12)

    print(config)

    # Run line identification
    print("\nStep 4: Running line identification (this may take a while)...")
    spectuner.run_line_identification(config, result_dir)
    print("Line identification complete.")

    # Load and display results
    print("\nStep 5: Loading identification results...")
    result_mgr = spectuner.ResultManager(result_dir)
    print(result_mgr)

    # Use combine-phase results if available, otherwise warn and skip plotting
    try:
        res = result_mgr.load_ident_result("combine", "combine")
        result_phase = "combine"
        print("Using combine-phase identification result.")
        print(res.derive_df_mol())

        # Plot identification results
        print("\nStep 6: Plotting identification results...")
        paginated_spectral_plot(config, result_dir / "identification_results.pdf",
                                ident_result=res)
    except ValueError:
        print("WARNING: Combine phase produced no results.")
        print("Single-phase identifications are listed above.")
        print("Consider widening the frequency window to allow more transitions per species.")
        res = None
        result_phase = None

    # Candidate summary (only meaningful if combine phase succeeded)
    if result_phase is not None:
        print("\nStep 7: Deriving molecule candidate summary...")
        df_cand = result_mgr.derive_df_mol_master()
        print(df_cand)

    # NOTE: The steps below (query_line, load_ident_result for a specific candidate,
    # and modify) are from the tutorial and need to be customised for your data.
    # Inspect df_cand above to choose a candidate species ID and a frequency to query,
    # then uncomment and edit the lines below.
    #
    # result_mgr.query_line(<frequency_in_MHz>)
    #
    # res_cand = result_mgr.load_ident_result(result_phase, "<ID>_<species>")
    # print(res_cand.derive_df_mol())
    #
    # config = spectuner.load_config(result_dir/"config.pickle")
    # config.set_modificaiton_lists(include_id_list=[<ID>])
    # spectuner.modify(config, result_dir)
    #
    # result_mgr = spectuner.ResultManager(result_dir)
    # res_modify = result_mgr.load_ident_result("modified", "combine")
    # plot = spectuner.SpectralPlot.from_config(config)
    # plot.plot_ident_result(res_modify, kwargs_spec={"color": "r"})
    # plt.savefig(result_dir / "modified_results.pdf")

    print("\nDone.")
