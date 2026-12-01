# AI Assistance Documentation
# Tool: Claude (Anthropic)
# Date: December 1, 2026
# Claude helped design and write this parallel Monte Carlo script.
# We ran it on Great Lakes, reviewed the outputs, and can explain each line.

"""Monte Carlo uncertainty for the Michigan mean routine-checkup estimate.

Question: given the confidence interval on each county's CDC PLACES estimate,
how uncertain is the unweighted statewide mean?

Method: for each simulated "draw", sample every county's value from a normal
distribution (mean = the estimate, standard deviation from its 95% confidence
interval), then average across counties. Repeat many millions of times.

Parallel design: the total draws are split into a FIXED number of chunks.
Each chunk seeds its own random generator from its chunk index, so the final
answer is identical no matter how many cores are used.
"""

import argparse
import json
import os
import time
from multiprocessing import Pool
from pathlib import Path

import numpy as np
import pandas as pd

PROJECT_DIR = Path(__file__).resolve().parent.parent
DEFAULT_DATA = PROJECT_DIR / "data" / "places_county_2025.csv"
DEFAULT_OUT = PROJECT_DIR / "results" / "timings"

Z_95 = 1.96          # a 95% interval is about +/- 1.96 standard deviations
BASE_SEED = 183      # fixed seed so results are reproducible

# Only read the columns we need (faster, less memory than the whole CSV).
COLUMNS = [
    "StateAbbr", "MeasureId", "Data_Value_Type", "LocationName",
    "Data_Value", "Low_Confidence_Limit", "High_Confidence_Limit",
]
NUMERIC = ["Data_Value", "Low_Confidence_Limit", "High_Confidence_Limit"]


def select_michigan_checkups(data):
    """Michigan county CHECKUP estimates, keeping the confidence limits."""
    selected = data[
        (data["StateAbbr"] == "MI")
        & (data["MeasureId"] == "CHECKUP")
        & (data["Data_Value_Type"] == "Age-adjusted prevalence")
    ].copy()
    for col in NUMERIC:
        selected[col] = pd.to_numeric(selected[col], errors="coerce")
    selected = selected.dropna(subset=NUMERIC)
    return selected.sort_values("LocationName").reset_index(drop=True)


# Each worker process keeps these as module-level globals, set once by
# init_worker, so we don't resend the data with every chunk.
_MU = None
_SIGMA = None
_DRAWS_PER_CHUNK = None


def init_worker(mu, sigma, draws_per_chunk):
    global _MU, _SIGMA, _DRAWS_PER_CHUNK
    _MU, _SIGMA, _DRAWS_PER_CHUNK = mu, sigma, draws_per_chunk


def simulate_chunk(chunk_index):
    """Simulate one chunk; return one statewide mean per draw."""
    # Seeding with [BASE_SEED, chunk_index] makes each chunk's random numbers
    # depend only on the chunk, not on which worker ran it.
    rng = np.random.default_rng([BASE_SEED, chunk_index])
    draws = rng.normal(_MU, _SIGMA, size=(_DRAWS_PER_CHUNK, _MU.size))
    return draws.mean(axis=1)


def run_simulation(mu, sigma, total_draws, n_chunks, cores):
    """Run all chunks on `cores` cores; return all statewide means in order."""
    if total_draws % n_chunks != 0:
        raise ValueError("total_draws must be divisible by n_chunks")
    draws_per_chunk = total_draws // n_chunks
    init_worker(mu, sigma, draws_per_chunk)  # also needed for the serial path

    if cores == 1:
        # True serial baseline: a plain loop, no Pool overhead.
        results = [simulate_chunk(i) for i in range(n_chunks)]
    else:
        with Pool(cores, initializer=init_worker,
                  initargs=(mu, sigma, draws_per_chunk)) as pool:
            # map keeps results in chunk order; chunksize=1 balances the load.
            results = pool.map(simulate_chunk, range(n_chunks), chunksize=1)
    return np.concatenate(results)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--cores", type=int, default=1)
    parser.add_argument("--repeat", type=int, default=1)
    parser.add_argument("--draws", type=int, default=100_000_000)
    parser.add_argument("--chunks", type=int, default=640)
    parser.add_argument("--data", type=Path, default=DEFAULT_DATA)
    parser.add_argument("--out-dir", type=Path, default=DEFAULT_OUT)
    args = parser.parse_args()

    t_start = time.perf_counter()

    # ---- Section 1 (serial): read the CSV ----
    t0 = time.perf_counter()
    data = pd.read_csv(args.data, usecols=COLUMNS, low_memory=False)
    t_read = time.perf_counter() - t0

    # ---- Section 2 (serial): filter to Michigan CHECKUP ----
    t0 = time.perf_counter()
    counties = select_michigan_checkups(data)
    if counties.empty:
        raise ValueError("No Michigan routine-checkup estimates found.")
    mu = counties["Data_Value"].to_numpy()
    sigma = (counties["High_Confidence_Limit"]
             - counties["Low_Confidence_Limit"]).to_numpy() / (2 * Z_95)
    t_filter = time.perf_counter() - t0

    # ---- Section 3 (PARALLEL): the Monte Carlo draws ----
    t0 = time.perf_counter()
    means = run_simulation(mu, sigma, args.draws, args.chunks, args.cores)
    t_simulate = time.perf_counter() - t0

    # ---- Section 4 (serial): summarize ----
    t0 = time.perf_counter()
    ci_low, ci_high = np.percentile(means, [2.5, 97.5])
    result_mean = float(means.mean())
    t_combine = time.perf_counter() - t0

    t_total = time.perf_counter() - t_start

    record = {
        "cores": args.cores, "repeat": args.repeat,
        "slurm_job_id": os.environ.get("SLURM_JOB_ID", ""),
        "slurm_array_job_id": os.environ.get("SLURM_ARRAY_JOB_ID", ""),
        "node": os.uname().nodename,
        "total_draws": args.draws, "n_chunks": args.chunks,
        "n_counties": int(mu.size),
        "t_read": t_read, "t_filter": t_filter, "t_simulate": t_simulate,
        "t_combine": t_combine, "t_total": t_total,
        "mean": result_mean, "ci_low": float(ci_low), "ci_high": float(ci_high),
    }
    args.out_dir.mkdir(parents=True, exist_ok=True)
    out_file = args.out_dir / f"timing_p{args.cores}_rep{args.repeat}.json"
    out_file.write_text(json.dumps(record, indent=2))

    print(f"cores={args.cores} repeat={args.repeat} counties={mu.size}")
    print(f"mean={result_mean:.4f}  95% interval=[{ci_low:.4f}, {ci_high:.4f}]")
    print(f"read={t_read:.2f}s filter={t_filter:.2f}s "
          f"simulate={t_simulate:.2f}s combine={t_combine:.2f}s "
          f"total={t_total:.2f}s")


if __name__ == "__main__":
    main()
