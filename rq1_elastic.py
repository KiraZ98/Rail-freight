"""RQ1 with elastic yard capacity: cars above a limit are allowed but cost a penalty.

    python rq1_elastic.py

The base paper has hard yard limits, so the proposal uses an elastic "capacity belt" instead,
which penalises the flow above the limit (Lin, Wang & Zhao 2021). Scenarios, policies, capacity
levels and the reference plan are those of rq1_experiments.py (peak scaling, fractional trains),
so every run can be compared with its hard-limit run in results/rq1_runs.csv (without track
limit) and results/rq1_runs_tracks.csv (with track limit). The track limit stays hard.

Penalty: Lin, Wang & Zhao (2021), equation (16), give alpha = beta = 1500 (p. 8). We use the beta
term, beta x max(0, flow - upper bound), with our limit as the upper bound. The alpha term (inside
the belt) is left out: the paper gives no width of the belt. It gives no unit for 1500 either; we
read it as CNY per car above a limit, so a tenth and ten times the value are run as a sensitivity.
Classification (6) and sorting (7) each have their own limit, so a car that changes trains at a
yard where both are full pays twice.

Output: results/rq1_elastic.csv, one row per run (profit = after the penalty).
"""
import pandas as pd

import rq1_experiments as rq1
from model import solve
from read_data import read_data

# ---- settings ----
PENALTIES = [1500, 150, 15000]  # 1500 = main case; the others are the sensitivity
TRACK_LIMITS = [False, True]


def run_instance(instance):
    """Run all scenarios, policies and penalties on one instance; returns one row per run."""
    base = read_data(rq1.DATA / instance)
    # the same reference plan as in rq1_experiments.py, solved with hard limits
    reference = solve(base, policy="mixed", integer_trains=rq1.INTEGER_TRAINS, time_limit=rq1.TIME_LIMIT)

    rows = []
    for growth in rq1.DEMAND_GROWTH:
        demand_data = rq1.add_demand_growth(base, growth)
        for level in rq1.CAPACITY_LEVELS:
            scenario = rq1.set_tracks(rq1.set_capacity(demand_data, reference, level))
            for track_limit in TRACK_LIMITS:
                for policy in rq1.POLICIES:
                    for penalty in PENALTIES:
                        result = solve(scenario, policy=policy, penalty=penalty, track_limit=track_limit,
                                       integer_trains=rq1.INTEGER_TRAINS, time_limit=rq1.TIME_LIMIT)
                        row = {"instance": instance, "demand_growth": growth, "capacity_level": level,
                               "policy": policy, "track_limit": track_limit, "penalty_per_car": penalty}
                        row.update(rq1.metrics(scenario, result))
                        row["penalty_paid"] = result["penalty"]
                        row["cars_above_limits"] = result["penalty"] / penalty
                        rows.append(row)
        print("done:", instance, ", demand +" + str(round(growth * 100)) + " %", flush=True)
    return pd.DataFrame(rows)


def main():
    runs = pd.concat([run_instance(instance) for instance in rq1.INSTANCES], ignore_index=True)
    runs.to_csv(rq1.RESULTS / "rq1_elastic.csv", index=False)

    main_case = runs[runs["penalty_per_car"] == PENALTIES[0]]
    index = ["track_limit", "demand_growth", "capacity_level", "instance"]
    profit = main_case.pivot(index=index, columns="policy", values="profit")
    advantage = 100 * (profit["mixed"] / profit["intree"] - 1)
    print("\nMixed over intree, penalty", PENALTIES[0], "(%, mean of the instances)")
    print(advantage.groupby(level=["track_limit", "capacity_level", "demand_growth"], sort=False).mean()
          .unstack("demand_growth").round(2).to_string())
    print("\n", len(runs), "runs, not proven optimal:", int((runs["status"] != "optimal").sum()),
          ", largest gap:", runs["gap"].max())


if __name__ == "__main__":
    main()
