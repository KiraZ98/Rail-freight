"""RQ3 check: the largest share of demand that can be served at all.

    python check_rq3_ceilings.py

rq3_experiments.py estimates this ceiling by bisection on eps. Here it is solved directly: all
costs are set to 0 and the revenue of a demand to its cars, so the model maximises the cars served.
Level "none" = without yard limits: what is then still not served cannot be carried on this
network (no connection, maximal frequencies, time limits). Capacity levels as in rq3_experiments.py,
from the profit-maximising plan with the original costs. Output: results/rq3_exact_ceilings.csv.
"""
import pandas as pd

import rq3_experiments as rq3
from model import solve
from read_data import read_data


def main():
    rows = []
    for instance in rq3.INSTANCES:
        base = read_data(rq3.DATA / instance)

        # the same network without costs: profit = cars served
        free = dict(base)
        free["car_cost"] = {p: 0 for p in base["car_cost"]}
        free["train_cost"] = {s: 0 for s in base["train_cost"]}
        free["revenue"] = dict(base["volume"])

        for whole in [False, True]:
            reference = solve(base, policy="mixed", eps=0.0, integer_trains=whole)
            for level in [1.0, 0.6, "none"]:
                if level == "none":
                    scenario = dict(free)
                    scenario["classification_capacity"] = {}
                    scenario["sorting_capacity"] = {}
                else:
                    scenario = rq3.set_capacity(free, reference, level)
                for policy in rq3.POLICIES:
                    result = solve(scenario, policy=policy, integer_trains=whole, time_limit=rq3.TIME_LIMIT)
                    rows.append({"instance": instance, "trains": "whole" if whole else "fractional",
                                 "capacity_level": level, "policy": policy, "status": result["status"],
                                 "ceiling": result["demand_served"] / result["total_demand"],
                                 "gap": result["gap"]})

    table = pd.DataFrame(rows)
    path = rq3.RESULTS / "rq3_exact_ceilings.csv"
    table.to_csv(path, index=False)
    print("Largest share of demand that can be served (%), mean of the instances")
    mean = table.pivot_table(index=["trains", "capacity_level"], columns="policy", values="ceiling")
    print((100 * mean[rq3.POLICIES]).round(1))
    print("not proven optimal:", int((table["status"] != "optimal").sum()), "of", len(table))
    print("Saved to", path)


if __name__ == "__main__":
    main()
