"""Compare the three methods of RQ2 on one instance.

    python compare_methods.py
"""
from pathlib import Path

from model import solve
from read_data import read_data
from two_stage import solve_two_stage

# ---- settings ----
FOLDER = Path(__file__).parent / "data" / "instances" / "xin2025_example"


def main():
    data = read_data(FOLDER)
    results = {
        "A": solve(data),                                   # integrated model [OM], exact
        "B": solve_two_stage(data),                         # decomposition, both stages exact
        "C": solve_two_stage(data, second_stage="greedy"),  # stage 1 exact, stage 2 greedy
    }
    for name, r in results.items():
        print(name, round(r["profit"], 2), len(r["accepted"]), round(r["runtime"], 3), "s", r["status"])


if __name__ == "__main__":
    main()
