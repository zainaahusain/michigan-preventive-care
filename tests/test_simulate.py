# AI Assistance Documentation
# Tool: Claude (Anthropic), December 1, 2026
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
import simulate  # noqa: E402


def make_data():
    return pd.DataFrame({
        "StateAbbr": ["MI", "MI", "MI", "OH", "MI"],
        "MeasureId": ["CHECKUP", "CHECKUP", "CHECKUP", "CHECKUP", "BPHIGH"],
        "Data_Value_Type": ["Age-adjusted prevalence"] * 5,
        "LocationName": ["Wayne", "Alcona", "Baraga", "Lucas", "Wayne"],
        "Data_Value": [79.5, 76.0, None, 77.0, 30.0],
        "Low_Confidence_Limit": [78.0, 74.0, 73.0, 75.0, 28.0],
        "High_Confidence_Limit": [81.0, 78.0, 77.0, 79.0, 32.0],
    })


def test_select_filters_and_drops_missing_and_sorts():
    out = simulate.select_michigan_checkups(make_data())
    assert list(out["LocationName"]) == ["Alcona", "Wayne"]


def test_serial_and_parallel_give_same_results():
    mu = np.array([79.5, 76.0, 77.0])
    sigma = np.array([0.8, 1.0, 1.2])
    serial = simulate.run_simulation(mu, sigma, 4000, 8, cores=1)
    parallel = simulate.run_simulation(mu, sigma, 4000, 8, cores=2)
    assert np.allclose(serial, parallel, atol=1e-12)


def test_results_are_reproducible():
    mu = np.array([79.5, 76.0])
    sigma = np.array([0.8, 1.0])
    a = simulate.run_simulation(mu, sigma, 1000, 4, cores=1)
    b = simulate.run_simulation(mu, sigma, 1000, 4, cores=1)
    assert np.array_equal(a, b)
