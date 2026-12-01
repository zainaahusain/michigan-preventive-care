# AI Assistance Documentation
# Tool: Claude (Anthropic), December 1, 2026
# Reads the timing files from every run and produces the speedup /
# efficiency table, the Amdahl prediction, and the speedup plot.

import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

TIMINGS_DIR = Path("results/timings")
OUT_TABLE = Path("results/scaling_table.csv")
OUT_PLOT = Path("results/speedup_plot.png")


def main():
    files = sorted(TIMINGS_DIR.glob("timing_p*_rep*.json"))
    if not files:
        raise SystemExit(f"No timing files found in {TIMINGS_DIR}")
    runs = pd.DataFrame([json.loads(f.read_text()) for f in files])
    runs["t_serial_part"] = runs["t_read"] + runs["t_filter"] + runs["t_combine"]

    # Correctness check: every run (any core count) should give the same answer.
    spread = runs["mean"].max() - runs["mean"].min()
    print(f"Max difference in result mean across all runs: {spread:.2e}")
    assert spread < 1e-9, "Serial and parallel results disagree!"

    # Baseline T(1) = mean total time over the 1-core repeats.
    t1 = runs.loc[runs["cores"] == 1, "t_total"].mean()

    # Amdahl: parallel fraction f from the 1-core (serial) runs' section times.
    serial = runs[runs["cores"] == 1]
    f = serial["t_simulate"].mean() / serial["t_total"].mean()
    print(f"Estimated parallel fraction f = {f:.4f}")
    print(f"Amdahl max speedup (p -> infinity) = {1 / (1 - f):.1f}")

    runs["speedup"] = t1 / runs["t_total"]
    rows = []
    for p, g in runs.groupby("cores"):
        rows.append({
            "cores": p,
            "n_runs": len(g),
            "T_mean_s": g["t_total"].mean(),
            "T_std_s": g["t_total"].std(ddof=1) if len(g) > 1 else 0.0,
            "speedup": g["speedup"].mean(),
            "speedup_std": g["speedup"].std(ddof=1) if len(g) > 1 else 0.0,
            "efficiency": g["speedup"].mean() / p,
            "amdahl_predicted": 1 / ((1 - f) + f / p),
            "t_simulate_mean_s": g["t_simulate"].mean(),
            "t_serial_part_mean_s": g["t_serial_part"].mean(),
        })
    table = pd.DataFrame(rows)
    OUT_TABLE.parent.mkdir(exist_ok=True)
    table.to_csv(OUT_TABLE, index=False, float_format="%.4f")
    print(table.to_string(index=False, float_format=lambda x: f"{x:.3f}"))

    # Plot: measured vs ideal vs Amdahl.
    cores = table["cores"].to_numpy()
    grid = np.linspace(1, cores.max(), 200)
    plt.figure(figsize=(7, 5))
    plt.errorbar(cores, table["speedup"], yerr=table["speedup_std"],
                 fmt="o-", capsize=3, label="Measured")
    plt.plot(grid, grid, "--", label="Ideal linear")
    plt.plot(grid, 1 / ((1 - f) + f / grid), ":", label=f"Amdahl (f={f:.3f})")
    plt.xlabel("Number of cores")
    plt.ylabel("Speedup S(p) = T(1) / T(p)")
    plt.title("Speedup of Monte Carlo simulation on Great Lakes")
    plt.legend()
    plt.grid(alpha=0.3)
    plt.tight_layout()
    plt.savefig(OUT_PLOT, dpi=150)
    print(f"Saved {OUT_TABLE} and {OUT_PLOT}")


if __name__ == "__main__":
    main()
