"""RQ3: relative profit loss (P0 - P_eps) / P0 on a common epsilon grid.

    python rq3_relative_loss.py

The proposal measures the profit-service trade-off by the relative profit loss
(P0 - P_eps) / P0 and expects it to grow under tight yard capacity and to be smaller for the
mixed policy than for a single policy. rq3_experiments.py samples five eps targets inside each
curve's own range, so two curves are never solved at the same eps. Here every curve of an
instance is solved on the same grid of eps values (one percentage point apart), so curves can
be compared point by point.

For every instance, capacity level and policy (one "curve"):
  1. P0, S_min  maximise profit without eps: the left end of the curve
  2. S_max      the largest share of demand that can be served at all: the right end
                (same trick as check_rq3_ceilings.py: all costs 0, revenue = cars)
  3. P_eps      maximise profit with "served >= eps x total demand" for every grid eps in
                [S_min, S_max]; for eps <= S_min the constraint is not binding, so P_eps = P0

Two losses are reported for every point:
  loss_own = (P0 - P_eps) / P0          the proposal's measure; P0 of the same curve: the pure
                                        price of serving more
  loss_ref = (P0_ref - P_eps) / P0_ref  P0_ref = mixed policy at published capacities: also
                                        counts what the capacity level and the policy cost

RQ3 builds on RQ1, so the capacity levels, their names and their definition are taken from
rq1_experiments.py (CAPACITY_LEVELS, set_capacity, level_name): "published" keeps the
capacities of the data; 1.0, 0.8 and 0.6 scale them from the mixed policy's plan at published
capacities. On the six small networks the published capacities never bind anywhere on the RQ3
curves (at most 50 % used), so "published" gives the same results as no yard limit at all.

Settings: by default the same as rq1_experiments.py (trains, track limit, capacity scaling),
so RQ3 always matches RQ1's main results. To prepare the other settings the team may choose:

    python rq3_relative_loss.py --trains whole      # whole trains instead of fractional
    python rq3_relative_loss.py --tracks off        # no track limit
    python rq3_relative_loss.py --scaling station   # capacity scaled per station
    python rq3_relative_loss.py --network german    # German network, set up as rq1_german.py

Outputs (results/, the suffix names the setting, e.g. _fractional_tracks_peak):
  rq3_relative_loss_runs.csv      one row per curve and eps
  rq3_relative_loss_curves.csv    one row per curve: P0, S_min, S_max
  rq3_relative_loss_frontiers.png one row per instance, one panel per capacity level
  rq3_relative_loss_summary.png   mean loss_own and loss_ref at the highest eps every curve reaches
"""
import argparse
import math

import matplotlib.pyplot as plt
from matplotlib.ticker import PercentFormatter
import numpy as np
import pandas as pd

import rq1_experiments as rq1
import rq3_experiments as rq3
from model import solve
from read_data import read_data


# ---- experiment settings ----
INSTANCES = rq3.INSTANCES          # the paper's case and five random networks
POLICIES = rq3.POLICIES            # mixed, intree, inseparable
# The same levels as RQ1: "published", 1.0, 0.8, 0.6 ("none" = no yard limit can be added)
CAPACITY_LEVELS = rq1.CAPACITY_LEVELS
# Taken from RQ1 (can be changed on the command line, see main()):
INTEGER_TRAINS = rq1.INTEGER_TRAINS        # README, Decision 5
TRACK_LIMIT = rq1.TRACK_LIMIT              # README, Decision 6; tracks from rq1.set_tracks()
# capacity scaling "peak" or "station" (README, Decision 3): rq1.CAPACITY_REFERENCE
GRID_STEP = 0.01                   # one percentage point between eps values
TIME_LIMIT = 600
TOLERANCE = 1e-6                   # solve the right end at S_max - TOLERANCE to avoid round-off


GERMAN = ["german_V19_D80_seed" + str(seed) for seed in [1, 2, 3]]
NETWORK = "small"


def suffix():
    """Names the setting in the result files, e.g. _fractional_tracks_peak (_german_... for Germany)."""
    return ("_german" if NETWORK == "german" else "") + ("_whole" if INTEGER_TRAINS else "_fractional") \
        + ("_tracks" if TRACK_LIMIT else "") + "_" + rq1.CAPACITY_REFERENCE
COLOUR = {"mixed": "#2a78d6", "intree": "#eb6834", "inseparable": "#1baf7a"}
MARKER = {"mixed": "o", "intree": "s", "inseparable": "^"}


def level_name(level):
    """The RQ1 name of a capacity level: "published", "100 %", "80 %", "60 %"."""
    return "no yard limit" if level == "none" else rq1.level_name(level)


def run(data, policy, eps=None):
    """Maximise profit; eps = minimum share of demand (in cars) that must be served.
    The track limit applies when it is switched on and the scenario has track counts."""
    return solve(data, policy=policy, eps=eps, integer_trains=INTEGER_TRAINS, time_limit=TIME_LIMIT,
                 track_limit=TRACK_LIMIT and bool(data.get("tracks")))


def without_yard_limits(data):
    scenario = dict(data)
    scenario["classification_capacity"] = {}
    scenario["sorting_capacity"] = {}
    scenario["tracks"] = {}
    return scenario


def scenario_for(data, reference, level):
    """The instance at one capacity level, exactly as in RQ1 (rq1.set_capacity, rq1.set_tracks)."""
    if level == "none":
        return without_yard_limits(data)
    scenario = rq1.set_capacity(data, reference, level)
    if TRACK_LIMIT:
        scenario = rq1.set_tracks(scenario)
    return scenario


def cars_only(data):
    """Same network with all costs 0 and revenue = cars: maximising profit = maximising service."""
    free = dict(data)
    free["car_cost"] = {p: 0 for p in data["car_cost"]}
    free["train_cost"] = {s: 0 for s in data["train_cost"]}
    free["revenue"] = dict(data["volume"])
    return free


def share(result):
    return result["demand_served"] / result["total_demand"]


def run_instance(instance):
    """Solve all curves of one instance on a common eps grid."""
    base = read_data(rq3.DATA / instance)
    free = cars_only(base)
    # capacity levels are scaled from this plan; as in RQ1 it is solved without a track limit
    reference = solve(base, policy="mixed", integer_trains=INTEGER_TRAINS, time_limit=TIME_LIMIT)

    # Steps 1 and 2: both ends of every curve
    curves = []
    for level in CAPACITY_LEVELS:
        scenario = scenario_for(base, reference, level)
        free_scenario = scenario_for(free, reference, level)
        for policy in POLICIES:
            left = run(scenario, policy)
            ceiling = run(free_scenario, policy)
            curves.append({"instance": instance, "capacity_level": level, "policy": policy,
                           "P0": left["profit"], "S_min": share(left), "S_max": share(ceiling),
                           "status_P0": left["status"], "status_S_max": ceiling["status"],
                           "scenario": scenario})
    p0_ref = next(c["P0"] for c in curves if c["capacity_level"] == CAPACITY_LEVELS[0] and c["policy"] == "mixed")

    # Step 3: the common grid, from the lowest S_min to the highest S_max of this instance
    low = math.floor(min(c["S_min"] for c in curves) / GRID_STEP) * GRID_STEP
    high = max(c["S_max"] for c in curves)
    grid = np.round(np.arange(low, high + GRID_STEP / 2, GRID_STEP), 6)

    rows = []
    for c in curves:
        # grid points inside the curve, plus both ends so that every curve is drawn in full
        points = [("grid", e) for e in grid if e <= c["S_max"] + TOLERANCE]
        points += [("S_min", c["S_min"]), ("S_max", c["S_max"] - TOLERANCE)]
        for kind, eps in points:
            if eps <= c["S_min"]:
                # constraint not binding: the profit-maximising plan already serves eps
                profit, served, status = c["P0"], c["S_min"], "not binding"
            else:
                result = run(c["scenario"], c["policy"], eps=float(eps))
                if result["status"] == "no solution":
                    continue  # just above S_max after rounding
                profit, served, status = result["profit"], share(result), result["status"]
            rows.append({"instance": instance, "capacity_level": c["capacity_level"],
                         "policy": c["policy"], "point": kind, "eps": float(eps),
                         "service_level": served, "profit": profit, "status": status,
                         "P0": c["P0"], "P0_ref": p0_ref,
                         "loss_own": (c["P0"] - profit) / c["P0"],
                         "loss_ref": (p0_ref - profit) / p0_ref})
        print(f"{instance}: {level_name(c['capacity_level'])}, {c['policy']}: "
              f"S_min={c['S_min']:.1%}, S_max={c['S_max']:.1%}", flush=True)

    for c in curves:
        del c["scenario"]
        c["P0_ref"] = p0_ref
    return rows, curves


def plot_frontiers(runs, path):
    """One row per instance, one panel per capacity level; profit as % of P0_ref."""
    instances = list(dict.fromkeys(runs["instance"]))
    figure, axes = plt.subplots(len(instances), len(CAPACITY_LEVELS), squeeze=False,
                                figsize=(4.2 * len(CAPACITY_LEVELS), 3.0 * len(instances)),
                                sharex="row", sharey="row", facecolor="white")
    for r, instance in enumerate(instances):
        for col, level in enumerate(CAPACITY_LEVELS):
            axis = axes[r, col]
            for policy in POLICIES:
                part = runs[(runs["instance"] == instance) & (runs["capacity_level"] == level)
                            & (runs["policy"] == policy)]
                # draw the curve from its left end S_min to its right end S_max
                part = part[(part["status"] != "not binding") | (part["point"] == "S_min")]
                part = part.sort_values("service_level")
                axis.plot(part["service_level"], part["profit"] / part["P0_ref"],
                          color=COLOUR[policy], marker=MARKER[policy], markersize=5,
                          linewidth=2, markeredgecolor="white", markeredgewidth=0.8,
                          linestyle="--" if policy == "mixed" else "-",
                          zorder=3 if policy == "mixed" else 2, label=policy)
            axis.set_title(f"{instance.replace('random_V10_S80_D40_', '')}, {level_name(level)}",
                           loc="left", fontsize=10)
            axis.xaxis.set_major_formatter(PercentFormatter(1.0, decimals=0))
            axis.yaxis.set_major_formatter(PercentFormatter(1.0, decimals=0))
            axis.grid(color="#e1e0d9", linewidth=0.8)
            axis.spines[["top", "right"]].set_visible(False)
            if r == len(instances) - 1:
                axis.set_xlabel("Share of demand served")
            if col == 0:
                axis.set_ylabel("Profit, % of P0_ref")
    handles, labels = axes[0, 0].get_legend_handles_labels()
    figure.legend(handles, labels, loc="lower center", ncol=3, frameon=False)
    figure.suptitle("RQ3: profit–service frontiers (P0_ref = mixed policy, published capacities)",
                    x=0.01, ha="left")
    figure.tight_layout(rect=(0, 0.03, 1, 0.98))
    figure.savefig(path, dpi=150)
    plt.close(figure)


def common_top(runs, curves):
    """For each instance: loss at the highest grid eps that every curve can reach."""
    rows = []
    for instance, part in runs[runs["point"] == "grid"].groupby("instance"):
        reach = curves[curves["instance"] == instance]["S_max"].min()
        eps_top = part[part["eps"] <= reach + TOLERANCE]["eps"].max()
        rows.append(part[np.isclose(part["eps"], eps_top)])
    return pd.concat(rows)


def plot_summary(top, path):
    """Two panels: the proposal's loss_own and the common-base loss_ref."""
    figure, axes = plt.subplots(1, 2, figsize=(12, 4.5), sharey=True, facecolor="white")
    width = 0.25
    labels = [level_name(l) for l in CAPACITY_LEVELS]
    for axis, column, title in [
        (axes[0], "loss_own", "(P0 − P_eps) / P0, P0 of each curve (proposal)"),
        (axes[1], "loss_ref", "(P0_ref − P_eps) / P0_ref, P0_ref = mixed, published"),
    ]:
        mean = top.pivot_table(index="capacity_level", columns="policy", values=column, sort=False)
        for k, policy in enumerate(POLICIES):
            x = np.arange(len(CAPACITY_LEVELS)) + (k - 1) * width
            values = [mean.loc[level, policy] for level in CAPACITY_LEVELS]
            axis.bar(x, values, width - 0.03, color=COLOUR[policy], label=policy)
            for xi, v in zip(x, values):
                axis.text(xi, v, f"{v:.0%}", ha="center", va="bottom", fontsize=8, color="#52514e")
        axis.set_xticks(np.arange(len(CAPACITY_LEVELS)), labels, fontsize=9)
        axis.yaxis.set_major_formatter(PercentFormatter(1.0, decimals=0))
        axis.set_title(title, loc="left", fontsize=10)
        axis.grid(axis="y", color="#e1e0d9", linewidth=0.8)
        axis.set_axisbelow(True)
        axis.spines[["top", "right"]].set_visible(False)
    axes[0].set_ylabel("Relative profit loss")
    axes[0].legend(frameon=False, ncol=3, loc="upper left")
    figure.suptitle("RQ3: profit loss at the highest service level every case of an instance can "
                    "reach (mean of the instances)", x=0.01, ha="left", fontsize=11)
    figure.tight_layout()
    figure.savefig(path, dpi=150)
    plt.close(figure)


def print_summary(curves, top):
    order = lambda table: table.reindex(CAPACITY_LEVELS)[POLICIES]
    print("\n=== RQ3 relative profit loss: mean of the instances ===")
    print("\nLeft end S_min and right end S_max of the curves (share of demand served):")
    print((100 * order(curves.pivot_table(index="capacity_level", columns="policy",
                                          values="S_min", sort=False))).round(1).to_string())
    print((100 * order(curves.pivot_table(index="capacity_level", columns="policy",
                                          values="S_max", sort=False))).round(1).to_string())
    curves = curves.assign(capacity_cost=(curves["P0_ref"] - curves["P0"]) / curves["P0_ref"])
    print("\nProfit lost without any service requirement, (P0_ref - P0) / P0_ref (%):")
    print((100 * order(curves.pivot_table(index="capacity_level", columns="policy",
                                          values="capacity_cost", sort=False))).round(1).to_string())
    print("\nAt the highest eps every curve of the instance reaches (eps per instance: "
          + ", ".join(f"{e:.0%}" for e in top.groupby("instance")["eps"].first()) + "):")
    for column, name in [("loss_own", "loss_own = (P0 - P_eps) / P0, the proposal's measure"),
                         ("loss_ref", "loss_ref = (P0_ref - P_eps) / P0_ref")]:
        print(f"  {name} (%):")
        print((100 * order(top.pivot_table(index="capacity_level", columns="policy",
                                           values=column, sort=False))).round(1).to_string())


def main():
    global INTEGER_TRAINS, TRACK_LIMIT, INSTANCES, NETWORK, TIME_LIMIT, GRID_STEP
    parser = argparse.ArgumentParser(description="RQ3 relative profit loss. Defaults: as in RQ1.")
    parser.add_argument("--trains", choices=["fractional", "whole"],
                        default="whole" if INTEGER_TRAINS else "fractional")
    parser.add_argument("--tracks", choices=["on", "off"], default="on" if TRACK_LIMIT else "off")
    parser.add_argument("--scaling", choices=["peak", "station"], default=rq1.CAPACITY_REFERENCE)
    parser.add_argument("--network", choices=["small", "german"], default="small",
                        help="german: as rq1_german.py, real track counts fixed at every level, 120 s")
    parser.add_argument("--grid", type=float, default=GRID_STEP, help="eps step (0.01 = 1 pp)")
    args = parser.parse_args()
    NETWORK = args.network
    GRID_STEP = args.grid
    if NETWORK == "german":
        INSTANCES = GERMAN
        rq1.TRACKS_SOURCE = "data"   # the Bundestag track counts, as in rq1_german.py
        TIME_LIMIT = 120             # as in rq1_german.py
    INTEGER_TRAINS = args.trains == "whole"
    TRACK_LIMIT = args.tracks == "on"
    rq1.CAPACITY_REFERENCE = args.scaling   # rq1.set_capacity reads this setting
    tag = suffix()
    print(f"Setting: {NETWORK} network, {args.trains} trains, track limit {args.tracks}, "
          f"{args.scaling} scaling, eps step {GRID_STEP}", flush=True)

    rq3.RESULTS.mkdir(parents=True, exist_ok=True)
    all_rows, all_curves = [], []
    for instance in INSTANCES:
        rows, curves = run_instance(instance)
        all_rows += rows
        all_curves += curves
    setting = {"network": NETWORK, "trains": args.trains, "track_limit": args.tracks,
               "scaling": args.scaling}
    runs = pd.DataFrame(all_rows).assign(**setting)
    curves = pd.DataFrame(all_curves).assign(**setting)

    runs.to_csv(rq3.RESULTS / f"rq3_relative_loss_runs{tag}.csv", index=False)
    curves.to_csv(rq3.RESULTS / f"rq3_relative_loss_curves{tag}.csv", index=False)
    top = common_top(runs, curves)
    plot_frontiers(runs, rq3.RESULTS / f"rq3_relative_loss_frontiers{tag}.png")
    plot_summary(top, rq3.RESULTS / f"rq3_relative_loss_summary{tag}.png")
    print_summary(curves, top)

    solved = runs[runs["status"] != "not binding"]
    print(f"\n{len(solved)} eps runs, not proven optimal: {int((solved['status'] != 'optimal').sum())}")
    print(f"Saved results/rq3_relative_loss_*{tag}.csv and .png")


if __name__ == "__main__":
    main()
