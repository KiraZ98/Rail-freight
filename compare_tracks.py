"""Compare the RQ1 runs without and with the track limit.

    python compare_tracks.py

Reads results/rq1_runs.csv and results/rq1_runs_tracks.csv (rq1_experiments.py).
"""
import pandas as pd

from rq1_experiments import RESULTS

# ---- settings ----
KEY = ["instance", "demand_growth", "capacity_level", "policy"]
LEVELS = ["demand_growth", "capacity_level"]
TOLERANCE = 0.01  # %: differences below Gurobi's MIP gap (1e-4) mean nothing


def advantage(runs):
    """Profit of mixed above intree in %, mean of the instances."""
    profit = runs["profit"].unstack("policy")
    return (100 * (profit["mixed"] - profit["intree"]) / profit["intree"]).groupby(level=LEVELS).mean()


def main():
    without = pd.read_csv(RESULTS / "rq1_runs.csv").set_index(KEY)
    with_tracks = pd.read_csv(RESULTS / "rq1_runs_tracks.csv").set_index(KEY)

    # 1. Is the limit active? Number of stations at their track limit, and the busiest station's use
    active = with_tracks["track_limits_reached"].groupby(level=LEVELS).mean()
    use = with_tracks["peak_track_utilisation"].groupby(level=LEVELS).mean()
    print("Stations at their track limit (mean per run) and track use of the busiest station")
    print(pd.DataFrame({"at_limit": active.round(2), "peak_use_%": (100 * use).round(0)}).to_string())

    # 2. Does it change the advantage of mixed over intree?
    print()
    print("Profit of mixed above intree (%, mean over instances)")
    print(pd.DataFrame({"without_tracks": advantage(without).round(1),
                        "with_tracks": advantage(with_tracks).round(1)}).to_string())

    # 3. A limit can never raise the profit: list runs where it does by more than the tolerance,
    #    and rows that are missing in one of the two files
    loss = 100 * (without["profit"] - with_tracks["profit"]) / without["profit"]
    bad = loss[~(loss > -TOLERANCE)]
    print()
    print("Rows without / with:", len(without), len(with_tracks))
    print("Runs where the track limit raises profit, or rows that do not match:", len(bad))
    if len(bad):
        print(bad.to_string())


if __name__ == "__main__":
    main()
