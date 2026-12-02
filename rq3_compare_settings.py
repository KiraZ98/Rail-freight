"""RQ3: do the conclusions depend on the open team decisions (trains, track limit, scaling)?

    python rq3_compare_settings.py

Reads every results/rq3_runs_<setting>.csv of the six small networks written by rq3_experiments.py
and puts the headline numbers of all settings side by side:
  - loss_own = (P0 - P_eps) / P0 at the highest eps every curve of an instance reaches,
    mean of the instances (the proposal's measure)
  - S_max, the largest share of demand that can be served, mean of the instances
Output: results/rq3_compare_settings.csv and the tables printed below.
"""
from pathlib import Path

import pandas as pd

import rq3_experiments as rq3

# ---- settings ----
RESULTS = Path(__file__).parent / "results"


def level(value):
    """Capacity level as written in the result files: text or a number."""
    return value if value in ("published", "none") else float(value)


def main():
    tables = []
    for path in sorted(RESULTS.glob("rq3_runs_*.csv")):
        if "_german_" in path.name:
            continue  # other network, other comparison point (README, RQ3 on the German network)
        runs = pd.read_csv(path)
        curves = pd.read_csv(path.with_name(path.name.replace("_runs_", "_curves_")))
        for table in (runs, curves):
            table["capacity_level"] = table["capacity_level"].map(level)
        setting = path.stem.replace("rq3_runs_", "")
        top = rq3.common_top(runs, curves)
        loss = top.groupby(["capacity_level", "policy"])["loss_own"].mean()
        ceiling = curves.groupby(["capacity_level", "policy"])["S_max"].mean()
        not_optimal = int((runs["status"].isin(["time limit"])).sum())
        tables.append(pd.DataFrame({"setting": setting, "loss_own": loss, "S_max": ceiling,
                                    "runs_not_optimal": not_optimal}).reset_index())
    table = pd.concat(tables)
    table.to_csv(RESULTS / "rq3_compare_settings.csv", index=False)

    levels = [x for x in rq3.CAPACITY_LEVELS if x in set(table["capacity_level"])]
    for column, name in [("loss_own", "(P0 - P_eps) / P0 at the common highest eps (%)"),
                         ("S_max", "largest share of demand served, S_max (%)")]:
        print(f"\n=== {name}, mean of the instances ===")
        wide = table.pivot_table(index=["capacity_level", "policy"], columns="setting", values=column)
        wide = wide.reindex([(x, p) for x in levels for p in rq3.POLICIES])
        print((100 * wide).round(1).to_string())
    print("\nRuns stopped by the time limit:",
          table.groupby("setting")["runs_not_optimal"].first().to_dict())


if __name__ == "__main__":
    main()
