"""RQ3: relative profit loss for the same extra service on every curve.

    python rq3_equal_steps.py

rq3_experiments.py compares all curves of an instance at one common eps. With tight yards this
asks for much more service than the profit-maximising plan already gives (8.3 percentage points
at 60 % capacity) than with loose yards (0.8 at published capacities), and both the capacity and
this difference raise the loss. Here every curve has to serve the same extra share of demand
above its own profit-maximising plan:

    loss = (P0 - P_eps) / P0   with   eps = S_min + 2, 4 or 6 percentage points

P0, S_min and S_max are read from results/rq3_curves_<setting>.csv (run
rq3_experiments.py first), the setting is RQ1's. Only instances whose 12 curves all reach the
step are compared. Output: results/rq3_equal_steps_<setting>.csv.
"""
import pandas as pd

import rq1_experiments as rq1
import rq3_experiments as rq3
from model import solve
from read_data import read_data

# ---- settings ----
STEPS = [0.02, 0.04, 0.06]
SETTINGS = rq3.SETTINGS  # as in RQ1


def solve_all_steps(curves):
    """Solve every curve at every step above its own S_min; returns one row per run."""
    rows = []
    for instance, part in curves.groupby("instance", sort=False):
        base = read_data(rq1.DATA / instance)
        reference = solve(base, policy="mixed", integer_trains=SETTINGS["integer_trains"],
                          time_limit=SETTINGS["time_limit"])
        for _, c in part.iterrows():
            level = "published" if c["capacity_level"] == "published" else float(c["capacity_level"])
            scenario = rq3.scenario_for(base, reference, level, SETTINGS)
            for step in STEPS:
                eps = c["S_min"] + step
                row = {"instance": instance, "capacity_level": rq1.level_name(level), "policy": c["policy"],
                       "step": step, "eps": eps, "P0": c["P0"], "profit": None, "loss": None,
                       "status": "above S_max"}
                if eps <= c["S_max"] - rq3.TOLERANCE:
                    result = rq3.run(scenario, c["policy"], SETTINGS, eps=eps)
                    row["status"] = result["status"]
                    if result["status"] != "no solution":
                        row["profit"] = result["profit"]
                        row["loss"] = (c["P0"] - result["profit"]) / c["P0"]
                rows.append(row)
        print("done:", instance, flush=True)
    return pd.DataFrame(rows)


def print_tables(table):
    """Relative loss per step, and the cost of the first step in money."""
    levels = [rq1.level_name(level) for level in rq3.CAPACITY_LEVELS]
    for step in STEPS:
        part = table[table["step"] == step]
        complete = part.groupby("instance")["loss"].apply(lambda loss: loss.notna().all())
        part = part[part["instance"].isin(complete[complete].index)]
        print("\n=== +" + str(round(100 * step)) + " percentage points above the own plan, "
              + str(part["instance"].nunique()) + " instances: loss (%) ===")
        for name in ["mean", "median"]:
            wide = part.pivot_table(index="capacity_level", columns="policy", values="loss", aggfunc=name)
            print(name)
            print((100 * wide.reindex(levels)[rq3.POLICIES]).round(1))
    # the same in money: profit given up per extra percentage point of demand served
    table["cost"] = (table["P0"] - table["profit"].astype(float)) / (100 * table["step"]) / 1000
    part = table[table["step"] == STEPS[0]]
    print("\n=== Cost per extra percentage point at +2 points, thousand CNY per day, all instances ===")
    for name in ["mean", "median"]:
        wide = part.pivot_table(index="capacity_level", columns="policy", values="cost", aggfunc=name)
        print(name)
        print(wide.reindex(levels)[rq3.POLICIES].round(0))


def main():
    setting = rq3.suffix(SETTINGS)[1:]
    curves = pd.read_csv(rq1.RESULTS / ("rq3_curves_" + setting + ".csv"))
    table = solve_all_steps(curves)
    path = rq1.RESULTS / ("rq3_equal_steps_" + setting + ".csv")
    table.to_csv(path, index=False)

    print_tables(table)
    solved = table[table["status"] != "above S_max"]
    print("\n", len(solved), "runs, not proven optimal:", int((solved["status"] != "optimal").sum()))
    print("Saved to", path)


if __name__ == "__main__":
    main()
