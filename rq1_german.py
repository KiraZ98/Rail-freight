"""RQ1 on the German network, with the scenario grid and metrics of rq1_experiments.py.

    python rq1_german.py fractional
    python rq1_german.py whole

Difference to rq1_experiments.py: the track limit uses the real track counts (Bundestag),
fixed at every capacity level (TRACKS_SOURCE = "data"), so that tightening the capacity does
not also remove tracks. Output: results/rq1_german_fractional.csv or rq1_german_whole.csv,
written after every instance. Runs that stop at the time limit keep their status and MIP gap.
"""
import sys
import time

import gurobipy as gp
import pandas as pd

import rq1_experiments as rq1
from model import solve

TIME_LIMIT = 120  # seconds per run
RETRIES = 120     # if Gurobi fails (e.g. licence server not reachable): wait a minute, try again


def solve_with_retry(*args, **kwargs):
    for attempt in range(RETRIES):
        try:
            return solve(*args, **kwargs)
        except gp.GurobiError as error:
            print("Gurobi error, retrying in 60 s:", error, flush=True)
            time.sleep(60)
    return solve(*args, **kwargs)


def main(trains):
    rq1.INSTANCES = ["german_V19_D80_seed" + str(seed) for seed in [1, 2, 3]]
    rq1.INTEGER_TRAINS = trains == "whole"
    rq1.TRACK_LIMIT = True
    rq1.TRACKS_SOURCE = "data"
    rq1.TIME_LIMIT = TIME_LIMIT
    rq1.solve = solve_with_retry
    path = rq1.RESULTS / ("rq1_german_" + trains + ".csv")

    parts = []
    for instance in rq1.INSTANCES:
        parts.append(rq1.run_grid(instance))
        pd.concat(parts, ignore_index=True).to_csv(path, index=False)
    runs = pd.concat(parts, ignore_index=True)
    rq1.print_summary(runs)
    print()
    print("runs:", len(runs), "| not proven optimal:", int((runs["status"] != "optimal").sum()),
          "| largest MIP gap:", round(runs["gap"].max(), 5))
    print("Saved to", path)


if __name__ == "__main__":
    if len(sys.argv) != 2 or sys.argv[1] not in ("fractional", "whole"):
        sys.exit("usage: python rq1_german.py fractional|whole")
    main(sys.argv[1])
