# Mixed blocking policies under classification yard capacity limits

AMORE project, TU Dresden, winter term 2026/27. Base paper: Xin, Wu & Wang (2025),
*Rail freight transportation service network design with mixed blocking policies*,
Journal of Rail Transport Planning & Management 33, 100495.

**Rule for this repository: every input value comes from a cited source.** Each instance
folder has a `SOURCES.md` that names the paper table or document behind every file.
A value without a source is left blank, not guessed. Where the experiments need a value that no
source gives, it is our assumption and marked as such: 76 cars per track and day for yards other
than Maschen, the numbers of services and demands beyond ten stations, and the unit of the penalty
for elastic capacity.

## Files

| File | What it does |
|---|---|
| **Model** | |
| `read_data.py` | Step 1: reads the CSV files of an instance into one dictionary |
| `model.py` | Step 2: builds the Gurobi model and solves it |
| `main.py` | Step 3: runs the model for the three policies and prints the results |
| `two_stage.py` | Two-stage approach: express demands first, then non-express (decomposition or practical approach) |
| `greedy.py` | Greedy heuristic for stage 2 (Algorithm 2 of the base paper), used by `two_stage.py` |
| `test_model.py` | Checks that the model reproduces the published results, and every plan against its own routes |
| **Networks** | |
| `generate_instance.py` | Generates random instances with the recipe of the base paper (Section 6.1.1) |
| `build_german_instance.py` | Builds the German network as instances from the yard data and rail distances |
| **RQ1** | |
| `rq1_experiments.py` | Demand level x capacity level x policy on the small networks; saves a results table and figures |
| `rq1_elastic.py` | The same with elastic yard capacity (penalty above the limit) |
| `rq1_german.py` | The same on the German network, with fractional or whole trains and the real track counts |
| `check_tracks.py` | Tracks needed against tracks available per station |
| `compare_tracks.py` | RQ1 runs without and with the track limit, side by side |
| **RQ2** | |
| `rq2_experiments.py` | Exact model against the two-stage methods on all random networks; saves tables and figures |
| `compare_methods.py` | The three methods of RQ2 on one instance |
| **RQ3** | |
| `rq3_experiments.py` | Profit–service frontier with the ε-constraint and the relative profit loss (P0 − Pε)/P0, same settings as RQ1 |
| `rq3_compare_settings.py` | Compares the relative profit loss across train, track and scaling settings |
| `rq3_equal_steps.py` | Relative profit loss for the same extra service on every curve |
| `check_rq3_ceilings.py` | Solves the largest share of demand that can be served directly, with and without yard limits |
| **Data and results** | |
| `data/instances/xin2025_example/` | 8-station case of the base paper (Tables 10-12 and its services file) |
| `data/instances/xin2022_example/` | 5-station example of Xin (2022), Tables 4-8 |
| `data/instances/random_V10_S80_D40_seed1..5/` | Five random instances: 10 stations, 80 services, 40 demands |
| `data/instances/random_V10_S220_D260_*`, `random_V12_*`, `random_V15_*`, `random_V20_*` | Larger random instances, five seeds per size. The base paper has ten stations only; the sizes beyond that are our choice (`SOURCES.md`) |
| `data/instances/german_V19_D80_seed1..3/` | German network: 19 yards, 1,026 services, 80 synthetic demands (three demand sets) |
| `data/german/` | German yard data (Bundestag Drucksache 19/26856), yard coordinates, rail distances and the distance script |
| `results/` | RQ1, RQ2 and RQ3 run tables and figures |
| `AMORE_Proposal_Final.pdf` | The proposal as handed in (8 November 2026), without the cover page |

Every script has the same parts: what it does and how to run it (first lines), the settings, the
functions, and `main()` at the end.


## How to run

```bash
pip install -r requirements.txt
python test_model.py              # first: does everything work?
python main.py                    # one instance, three policies

python rq1_experiments.py         # RQ1
python rq1_elastic.py
python rq1_german.py fractional   # or: whole
python rq2_experiments.py         # RQ2
python rq3_experiments.py         # RQ3, options: --trains --tracks --scaling --network --grid
python rq3_equal_steps.py
python rq3_compare_settings.py

python generate_instance.py       # only to build the networks again
python build_german_instance.py   # after data/german/build_distances.py
```

The instance folder, `EPS` and `CAPACITY_FACTOR` are set at the top of `main.py`.

## How to use the model in your own script

```python
from read_data import read_data
from model import solve

data = read_data("data/instances/xin2025_example")
result = solve(data, policy="mixed", capacity_factor=0.8)
print(result["profit"], result["accepted"], result["routes"])
```

`solve` options:

| Option | Meaning |
|---|---|
| `policy` | `"mixed"` (express inseparable, non-express intree), `"intree"` or `"inseparable"` |
| `eps` | Share of demand (in cars) that must be served; `None` = the model decides |
| `capacity_factor` | Multiplies the classification and sorting capacity of every station (`0.8` = 80 %) |
| `penalty` | If given, station capacity is elastic with this cost per car above each limit: the β term of equation (16) in Lin, Wang & Zhao (2021), who use 1500 but give no unit and no belt width (read here as CNY) |
| `integer_trains` | `False` = fractional trains per day as in the base paper; `True` = whole trains as in Xin (2022) |
| `time_limit` | Gurobi time limit in seconds |
| `track_limit` | `True` = every station may sort into at most its number of tracks; one track holds `cars_per_track` cars of one service (Xiao et al. 2020, constraints (8)-(10)) |
| `cars_per_track` | Cars per sorting track, default 200 (Xiao et al. 2020) |
| `mip_gap` | Gurobi stops at this gap, default 1e-4 (Gurobi's default) |

`data` is a plain dictionary, so single values can be changed before solving, for example
`data["classification_capacity"]["3"] = 500`.

The two-stage approach takes `policy`, `capacity_factor`, `penalty`, `time_limit`, `track_limit` and
`mip_gap` as well:

```python
from two_stage import solve_two_stage

result = solve_two_stage(data, practical=True)   # hierarchical planning used in practice
result = solve_two_stage(data, practical=False)  # decomposition [TM-1] + [TM-2]
result = solve_two_stage(data, second_stage="greedy")  # stage 2 by the greedy heuristic (Algorithm 2)
```

## The model

Model [OM] of the base paper, equations (1)-(13): profit objective, flow conservation,
one service per leg, time limit for express demands, intree rule for non-express demands,
classification and sorting capacity per station, train capacity, maximal service frequency.
The equation numbers are written next to each constraint in `model.py`.

The intree rule is written with one "tree" variable per destination instead of the paper's
pairwise constraints (5). Both forms allow the same solutions; ours needs far fewer constraints.

Our extensions, marked `EXTENSION` in the code: the capacity factor, elastic capacity with a
penalty, the eps-constraint on demand served, and a hard track limit per station after
Xiao et al. (2020), constraints (8)-(10): every service leaving a station is one block and needs
ceil(cars / 200) sorting tracks; the tracks of all blocks may not exceed the station's tracks.
The step function is written with one integer variable per block (200 x tracks >= cars).

## Validation

| Published result | Paper | Our model |
|---|---|---|
| Base paper, 8-station case (Table 12): profit | 7,154,039.94 CNY | 7,154,039.94 CNY |
| total costs | 10,399,404.06 CNY | 10,399,404.06 CNY |
| accepted shipments | 26 of 30 | 26 of 30, same four rejected, same routes |
| Base paper, practical two-stage approach (Table 13): profit | 5,656,936.41 CNY | 5,656,936.41 CNY |
| stage profits (express + non-express) | 1,443,781.93 + 4,213,154.48 | 1,443,781.93 + 4,213,154.48 |
| accepted shipments | 24 of 30 | 24 of 30, same six rejected |
| Xin (2022), 5-station example: cost | 23,000 CNY | 23,000 CNY |

All values of the base paper's Tables 10-12 agree with the files in `xin2025_example`, and the
routes and costs of all 30 demands in Table 12 agree with our solution. Independently of the model, 211
plans (ten networks, all policies, hard, elastic and track limits, whole trains, two-stage) were
recomputed from their routes: every constraint holds and every profit is right. `test_model.py`
does the same on the 8-station case.

## RQ1 experiments

`rq1_experiments.py` runs every combination of demand level, capacity level and policy on
every instance in `INSTANCES` (36 runs per instance, 216 runs in about two minutes for the six
instances) and writes one results table and the figures per instance. The settings are at the top of
the file. With `TRACK_LIMIT = True`, the current setting, the table is `results/rq1_runs_tracks.csv`;
with `False` it is `results/rq1_runs.csv`, the table behind the first results below.

How the scenarios are defined:

- **Demand growth (+25 %, +50 %)** is added as one extra shipment per existing shipment, with
  volume and revenue in proportion. Enlarging the existing shipments does not work: a shipment
  cannot be split and every service has a maximal frequency, so larger shipments no longer
  fit on any service and profit falls as demand rises.
- **Capacity levels.** `"published"` uses the capacities of the data. For 100 %, 80 % and 60 %
  there are two definitions, chosen with `CAPACITY_REFERENCE`:
  - `"peak"` (default): all published capacities are scaled by one common factor so that at
    100 % the busiest station is exactly full in the unconstrained solution (mixed policy,
    base demand). Stations keep their published size ratios.
  - `"station"`: every station gets 100 / 80 / 60 % of the cars it handles in that solution.
    Every station is then equally tight, which leaves the policies little room to differ.
- **Metrics per run:** profit, demands and cars served, reclassifications per served car,
  share of cars on direct trains, train load factor, station utilisation, runtime and gap.
  With fractional trains the load factor is always 1; set `INTEGER_TRAINS = True` to use it.
- **Track limit** (`TRACK_LIMIT = True`): tracks per station = classification capacity / 76,
  rounded down (`read_data.tracks_from_capacity`, the one rule used by every script; 76 cars per
  track and day at Maschen, team data sheet). An assumption of ours: no source gives track counts
  for these networks. `TRACKS_SOURCE = "capacity"` recomputes them from each scenario's capacity,
  so tracks tighten with the capacity level; `"data"` keeps the `tracks` column of `nodes.csv`. Results go to files with the suffix `_tracks`;
  `check_tracks.py` shows whether the limit is tight, `compare_tracks.py` compares the runs.

### First results (preliminary): the paper's case and five random instances

Without track limit. Profit advantage of the mixed policy over the intree policy, mean of the six
instances:

| Capacity level | Base demand | +25 % demand | +50 % demand |
|---|---|---|---|
| published | 2.9 % | 4.2 % | 8.4 % |
| 100 % | 2.9 % | 4.2 % | 7.1 % |
| 80 % | 0.8 % | 3.0 % | 5.6 % |
| 60 % | 0.6 % | 3.4 % | 7.6 % |

- **Demand:** the mean advantage of mixed blocking grows with demand in every capacity level,
  but two networks drive it: at +50 % demand and published capacities the mean is 8.4 %, the
  median 3.6 %.
- **Capacity has no clear effect:** at base demand the advantage shrinks as capacity tightens;
  at higher demand it moves little and not in one direction. It differs a lot by instance:
  from 0 % in two of the six instances to over 20 % in two others at +50 % demand.
- Share of the inseparable policy's advantage over intree that mixed captures (pooled over
  the six instances): 79 % at base demand and published capacities, falling to 46 % at 60 %
  capacity; at +50 % demand it rises from 57 % to 77 % as capacity tightens.
- Mixed earns less than inseparable (on average 1.9 % less at base demand and 8.8 % less at
  +50 % with published capacities), and that gap narrows as capacity tightens.
- Reclassifications per served car: the mean falls as capacity tightens (0.55 to 0.46 at base
  demand), but this is not general. From published to 60 % capacity they fall in four of the six
  networks and rise in two (seeds 1 and 5), at every demand level.
- At the published capacities no station of the paper's case is more than 32 % used, so the
  capacity constraints (6) and (7) are not active in the paper's own example.

### Whole trains as a check on the small networks (preliminary)

`results/rq1_runs_integer.csv` (no track limit): 216 runs, all optimal in at most 4.2 s. Mixed over
intree, mean of the six networks:

| Capacity level | Base demand | +25 % demand | +50 % demand |
|---|---|---|---|
| published | 2.5 % | 3.8 % | 8.3 % |
| 100 % | 2.5 % | 3.9 % | 7.8 % |
| 80 % | 2.9 % | 3.7 % | 6.9 % |
| 60 % | 0.7 % | 3.8 % | 7.2 % |

- At published capacities the two settings agree (2.5 / 3.8 / 8.3 % against 2.9 / 4.2 / 8.4 %), and
  the advantage grows with demand in both.
- **At base demand and tight capacity they do not agree:** 2.9 % against 0.8 % at 80 %; the share
  mixed captures (pooled) is 98 % against 52 % at 80 % and 92 % against 46 % at 60 %. The fall to
  46 % reported above therefore holds for fractional trains only.
- The scaled levels use each setting's own reference plan, so only the published level compares
  the same capacities. There, whole trains cost 14 % of the profit at base demand (5.9 % on the
  German network) and trains are 88 % full.

### Track limit (preliminary)

Tracks per station = classification capacity / 76, rounded down (76 cars per track and day at
Maschen), so they tighten together with the capacity levels.

- At published capacities the limit is never active (busiest station uses 19-28 % of its tracks, mean over
  the networks, mixed policy).
- At the scaled levels it is active (busiest station 92-100 %).
- It never increases the advantage of mixed over intree, and reduces it at higher demand:
  at +50 % demand from 7.6 % to 6.6 % (60 % capacity) and from 5.6 % to 4.8 % (80 %).
  Likely reason: intree forms fewer, fuller blocks and so needs fewer tracks (to be checked).
- Still open: separate the effect of tracks from that of capacity (tighten only the tracks).

### Elastic yard capacity (preliminary)

`rq1_elastic.py`: every car above a yard limit costs a penalty instead of being forbidden (proposal;
β term of equation (16) in Lin, Wang & Zhao 2021). Same scenarios, levels and reference plan as the
hard-limit runs; 1,296 runs (3 penalties, with and without the hard track limit), all optimal.

**Penalty:** 1,500 per car above each limit is the paper's value (p. 8), but the paper gives no unit
and no belt width, so reading it as CNY is our assumption. A car earns 3,900-5,900 CNY here (median per
network). 150 and 15,000 are run as a sensitivity.

Mixed over intree, mean of the six networks, without track limit:

| Capacity level | Base: hard | 1,500 | +25 %: hard | 1,500 | +50 %: hard | 1,500 |
|---|---|---|---|---|---|---|
| published | 2.9 % | 2.9 % | 4.2 % | 4.2 % | 8.4 % | 8.4 % |
| 100 % | 2.9 % | 2.9 % | 4.2 % | 4.3 % | 7.1 % | 7.5 % |
| 80 % | 0.8 % | 2.2 % | 3.0 % | 3.3 % | 5.6 % | 6.9 % |
| 60 % | 0.6 % | 1.1 % | 3.4 % | 3.5 % | 7.6 % | 7.0 % |

- **The mean advantage of mixed is smaller at 60 % capacity than at published capacities in every
  setting:** hard limits and all three penalties, with and without track limit, at every demand level.
  The proposal expects it to grow. Network by network (1,500, no track limit) it is lower in 3, 2 and
  2 of 6 networks at base, +25 % and +50 % demand, higher in 0, 3 and 2, equal in the others.
- With hard limits the advantage drops at 80 % at base demand (2.9 to 0.8 %); with the belt it falls step
  by step (2.9, 2.2, 1.1 %).
- **The penalty value matters at tight capacity:** at 60 % and base demand the advantage is 2.7 %
  with 150, 1.1 % with 1,500 and 0.7 % with 15,000 (hard 0.6 %). 150 is close to no limit, 15,000
  close to a hard limit.
- **Routing:** with 1,500, cars that change trains fall from 0.55 to 0.47 per car at base demand and from
  0.45 to 0.37 at +50 % (published to 60 %), and the share of cars on direct trains rises at each
  demand level on average; but reclassifications fall in only 4, 5 and 4 of 6 networks.
- **The belt keeps more of the profit:** at 60 % capacity mixed keeps 90 / 88 / 86 % of its published
  profit (base / +25 % / +50 %, pooled, after the penalty) against 83 / 82 / 81 % with hard limits. 8-11 %
  of the cars served lie above a limit (a car over two limits counts twice).
- With the track limit the picture is the same (1,500: 2.9 / 2.9 / 2.0 / 1.0 % at base demand from
  published to 60 %). The track limit stays hard.

## RQ2 results (preliminary)

`rq2_experiments.py` solves every generated network with three methods: **A** exact model [OM],
**B** two-stage decomposition with both stages exact, **C** two-stage with the greedy stage 2.
Mixed policy, fractional trains, Gurobi with 600 s per call; means over 3-5 networks per size.

| Stations / services / demands | Time A | Time B | Time C | Gap B to A | Gap C to A |
|---|---|---|---|---|---|
| 10 / 80 / 40 | 0.07 s | 0.06 s | 0.01 s | 3.7 % | 5.4 % |
| 10 / 220 / 260 | 2.0 s | 1.3 s | 0.12 s | 2.8 % | 11.2 % |
| 15 / 300 / 300 | 3.8 s | 2.6 s | 0.22 s | 1.5 % | 8.3 % |
| 20 / 500 / 500 | 15.5 s | 9.8 s | 0.76 s | 4.6 % | 12.8 % |

- The exact model solves every network up to 20 stations to optimality in at most 19 s.
- **These results use seeds 1-3 (seeds 1-5 for 10 / 80 / 40) and one computer.** Seeds 4 and 5 and the
  12-station networks are new (1 December) and not in the table. On another computer the exact model
  takes 3-5 times as long (up to 78 s at 20 stations), so RQ2 has to be rerun as a whole on one
  machine; the profits do not depend on it.
- The decomposition alone (B) is only 1.3-1.6x faster; in the base paper (Table 8) it saves even
  less, about 1.5 % of the time. The speed comes from the greedy stage 2: C is 13-20x faster, and
  more so on larger networks.
- C earns 5-13 % less than A. The greedy step alone costs 1.7 % on the smallest networks and
  6.9-8.6 % on the larger ones (C against B); the paper reports 7.2 % on average (Table 9).
- On a laptop the exact model is limited by **memory** (x variables = services x demands), not
  by time: A and B are skipped above `MAX_EXACT_X` = 300,000 x variables.

## RQ3 experiments

`rq3_experiments.py` keeps profit maximisation as the objective and adds
served ≥ ε × total demand (ε-constraint). For every instance, capacity level and policy it solves
both ends of the profit–service curve and every ε of one common grid between them, and writes
`results/rq3_runs<setting>.csv`, `rq3_curves<setting>.csv` and two figures (`rq3_frontiers`, `rq3_summary`). The
settings are taken from `rq1_experiments.py`, so RQ3 always matches RQ1; `--trains`, `--tracks`,
`--scaling` and `--network german` select others. An earlier version of this
script (five ε per curve at 100 % and 60 % only, its own settings) was replaced by this one.

How the curves are defined:

- **Left end:** maximise profit without ε → profit P0 and the share of demand it serves, S_min.
- **Right end:** the largest share of demand that can be served at all, S_max (all costs 0,
  revenue = cars). `check_rq3_ceilings.py` solves it separately, without the track limit, as a
  check; both agree for the settings without the track limit.
- **Grid:** ε one percentage point (pp) apart, the same for every curve of an instance, so curves
  can be compared at the same ε. For ε ≤ S_min the constraint does not bind and Pε = P0.
- **Metric:** relative profit loss (P0 − Pε)/P0 with the curve's own P0 (the proposal's measure),
  taken at the highest ε that every curve of an instance reaches.

### First results (preliminary): the paper's case and five random instances

`rq3_experiments.py` with RQ1's setting (fractional trains, track limit, peak scaling): 889 ε
runs, all optimal. Relative profit loss (P0 − Pε)/P0, mean of the six instances, at the highest
ε every curve reaches (37, 15, 42, 29, 35 and 65 %):

| Capacity level | Mixed | Intree | Inseparable |
|---|---|---|---|
| published | 7.9 % | 8.7 % | 6.0 % |
| 100 % | 8.7 % | 9.7 % | 7.0 % |
| 80 % | 24.1 % | 30.2 % | 20.5 % |
| 60 % | 83.8 % | 85.7 % | 83.3 % |

- **The loss grows as capacity tightens:** 8 % → 24 % → 84 % for mixed. This is the proposal's measure,
  and its expectation ("increase dramatically") holds. How strong the rise is depends on the
  comparison point: the common ε asks for 0.8 pp more service than the profit-maximising plan at
  published capacities, but 4.9 pp at 80 % and 8.3 pp at 60 % (see the same extra service, below).
- On average inseparable loses least and intree most at every capacity level, so the expectation that
  mixed loses less than a single policy holds against intree only. The gap between the policies is
  largest at 80 % and nearly gone at 60 %.
- **Per network the policies mostly tie.** At every capacity level mixed loses less than intree in
  two of the six networks and the same in the other four; inseparable loses less than mixed in two
  or three and the same in the rest. Mixed never loses more than intree, and inseparable never more
  than mixed. Which networks differ changes with the level, and one network can drive the mean: at
  80 % the mean gap of mixed over intree (6.1 pp) comes almost all from seed 2 (35.7 % against
  71.3 %). Medians, mixed / intree / inseparable: 5.4 / 6.3 / 5.2 % at published, 6.8 / 7.7 / 6.8 %
  at 100 %, 28.6 / 29.1 / 22.9 % at 80 %, 59.8 / 60.6 / 58.5 % at 60 %. The 60 % means (about
  84 %) are pulled up by seed 5 (198 %) and seed 2 (111 %).
- Tight capacity narrows the curves: S_min falls from 36.4 % to 28.9 % and S_max from 47.0 % to
  37.9 % (mixed, 100 % against 60 %). Without any service requirement, mixed already loses 7.5 %
  of its profit at 80 % and 15.5 % at 60 % (against published capacities).
- **About half of the demand is outside the trade-off.** Of the demand (mixed, 100 %), 36.4 % is
  served at maximum profit, 10.6 % could be served but does not pay, 4.1 % is lost to the yard
  limits and 48.9 % cannot be carried at all (missing connections, maximal frequencies, time
  limits, blocking rule). At 60 %: 28.9 / 9.0 / 13.2 / 48.9 %. The ε-constraint can only move the
  second share; tight yards take demand mainly from the first.
- **Tight capacity removes most of the policy difference in what can be served.** The gap between the
  inseparable and intree ceilings is 4.0 pp without yard limits, 1.9 pp (fractional) or 2.2 pp (whole
  trains) at 100 % and 0.3-0.4 pp at 60 % (`check_rq3_ceilings.py`, without track limit).
- Published capacities never bind on any RQ3 curve (at most 50 % used), so "published" gives the
  same results as no yard limit at all.
- Many curves end with negative profit: the last points of service cost more than the whole profit.
- Base demand only, six networks of 8-10 stations, synthetic demand.

### The same extra service on every curve (preliminary)

`rq3_equal_steps.py` (200 runs, all optimal): every curve has to serve the same extra share of demand
above its own profit-maximising plan. Relative loss of the mixed policy, median (mean):

| Extra service | Networks | published | 100 % | 80 % | 60 % |
|---|---|---|---|---|---|
| +2 pp | 6 | 1.4 % (2.5) | 3.3 % (4.2) | 1.0 % (5.8) | 4.2 % (18.1) |
| +4 pp | 4 | 4.1 % (4.1) | 6.0 % (9.3) | 6.2 % (7.9) | 8.0 % (26.7) |
| +6 pp | 3 | 12.7 % (13.1) | 14.0 % (15.8) | 18.4 % (18.4) | 16.7 % (19.7) |

- At 60 % the loss is higher than at published capacities in 5 of 6, 4 of 4 and 3 of 3 networks, but
  the rise is sharp in only two of them (seed 2: 7 to 83 % at +2 pp; seed 4: 2 to 85 % at +4 pp). In
  the other networks it is about 10 pp at most.
- In money, the first 2 pp cost 21, 38, 15 and 98 thousand CNY per pp and day (median, mixed;
  mean 41, 61, 35 and 129) at published, 100 %, 80 % and 60 %: clearly most at 60 %, but not
  step by step. An earlier version of this page compared the average slope of whole curves and found no
  difference between 100 % and 60 %; the steep ends of the curves hide it there.

### Other settings as a check on the small networks (preliminary)

`rq3_compare_settings.py`: 4,284 ε runs over five settings, all optimal. Relative profit loss of
mixed at the same ε as above, mean of the six networks:

| Capacity level | fractional | fractional + tracks (RQ1) | whole | whole + tracks | fractional + tracks, station |
|---|---|---|---|---|---|
| published | 8 % | 8 % | 13 % | 8 % | 0 % |
| 100 % | 10 % | 9 % | 17 % | 12 % | 0 % |
| 80 % | 28 % | 24 % | 34 % | 21 % | 0 % |
| 60 % | 64 % | 84 % | 127 % | 76 % | 19 % |

- With peak scaling the loss grows as capacity tightens and inseparable ≤ mixed ≤ intree holds in
  all four settings; the closest case is whole trains + tracks at 80 % (21.3 / 23.2 / 20.1 %).
- **The 60 % values are not robust** (64-127 %): the common ε is usually the right end of the 60 %
  curve, where the curve is steepest. The 80 % values are steadier, but there the mean gap between
  mixed and intree comes almost all from one network (seed 2).
- **Station scaling with the track limit** makes even 100 % too tight for the reference plan:
  S_min 24 % and S_max 25 / 18 / 11 % at 100 / 80 / 60 %, because tracks = floor(capacity / 76) bind
  before the capacity does: at 100 %, 12 of the 58 stations get no track and 16 only one (peak
  scaling: none and one), and the plan loses 12-45 % of its profit. The zeros only mean the common ε
  lies below those curves' S_min. RQ1's results use peak scaling and are not affected; it matters if
  the team chooses station scaling (Decisions 3 and 6).

## German network

`build_german_instance.py` turns the German yard data into three instances
(`german_V19_D80_seed1..3`, one per synthetic demand set). Every value and its source is listed
in each folder's `SOURCES.md`:

- **Yards:** the 20 yards with the most classification tracks (Bundestag Drucksache 19/26856).
  Seddin and Seddin Süd are 0.3 km apart and on the same rail point, so they are merged into one
  node with 60 tracks: 19 yards. Capacity = tracks x 76 cars per track per day.
- **Rail distances:** shortest paths on the OpenStreetMap main-line rail network
  (`data/german/build_distances.py`, all yard pairs connected; every yard lies within 0.7 km of its
  rail point, Köln-Kalk Nord 1.2 km). Rail distance is in the median 1.25 times the straight-line distance
  (1.11 to 1.60). Crossover tracks must stay in the network: a first version without them was up to
  39 % too long (Heilbronn - Nürnberg). Not yet compared with published route lengths.
- **Limit of the yard capacities:** only nine of the German sites are full marshalling yards
  (Bundestag 19/26856); the others are smaller node stations, some without a hump. 76 cars per
  track and day comes from Maschen and is probably too high for them.
- **Not yet German:** service classes, train and car costs, waiting times and demand follow the
  base paper's values and recipe; demand is synthetic (80 shipments per set).

Test at published capacities: all 18 runs (3 demand sets x 3 policies, with and without the track
limit) solve to optimality in 1-14 s. 94-99 % of the demand is served at maximum profit; the
busiest yard uses 47-70 % of its capacity and 33-54 % of its tracks, so nothing binds.

### RQ1 on the German network, fractional trains (preliminary)

`rq1_german.py fractional`: 108 runs, all optimal (up to 40 s). Real track counts, fixed at every
capacity level. Profit advantage of mixed over intree, mean of the three demand sets:

| Capacity level | Base demand | +25 % demand | +50 % demand |
|---|---|---|---|
| published | 0.70 % | 0.71 % | 0.71 % |
| 100 % | 0.71 % | 0.71 % | 0.72 % |
| 80 % | 0.71 % | 0.72 % | 0.77 % |
| 60 % | 0.73 % | 0.76 % | 0.86 % |

- The advantage is small and grows slightly as capacity tightens, unlike on the six small
  networks. Demand alone has no effect on it at published capacities.
- Mixed and inseparable earn the same within the solver's tolerance.
- Tight capacity lowers the share of demand served (96.9 % to 90.2 % at base demand, 96.9 % to
  83.0 % at +50 %) and shifts traffic to direct trains (reclassifications per car 0.17 to 0.15 and
  0.18 to 0.14, published against 60 %, mean).
- The real track counts never bind (busiest station 24-53 % of its tracks, mean, mixed policy).
- One network with three demand sets, so these are not three independent networks. Demand is synthetic.

### RQ1 on the German network, whole trains (preliminary, mostly not conclusive)

`rq1_german.py whole`: 108 runs, limit 120 s each on a laptop that was running another job. Only
31 are proven optimal (largest gap 2.1 %); the rest stopped at the limit.

- **Base demand is readable** (gaps up to 0.30 %): mixed earns 0.80-0.85 % more than intree at every
  capacity level (mean of three demand sets), with no trend as capacity tightens.
- **+25 % and +50 % demand are not:** the mean gap (0.7-1.1 %) is as large as the difference between
  the policies (0.6-0.8 %). The bounds prove mixed above intree in 8 of 24 scenarios there,
  and in 12 of 12 at base demand.
- Compared with fractional trains at base demand and published capacities, profit is 5.9 % lower
  (4.7 % over all three demand levels, most of them not proven optimal), trains are 93 % full, and far
  more cars change trains (0.66 against 0.17 per car, mixed).
- The slight growth of the advantage under tight capacity (fractional trains) can be neither
  confirmed nor refuted with these runs. They need more time, or fewer scenarios.

### RQ3 on the German network (preliminary)

`rq3_experiments.py --network german --grid 0.005`, set up as `rq1_german.py`: fractional
trains, real track counts fixed at every capacity level, 120 s per run, ε 0.5 pp apart. 227 ε runs,
all optimal. The common ε lies below most curves' S_min here, so the loss is taken at each curve's
own S_max. Relative profit loss, mean of the three demand sets:

| Capacity level | Mixed | Intree | Inseparable |
|---|---|---|---|
| published | 0.1 % | 0.1 % | 0.1 % |
| 100 % | 0.1 % | 0.1 % | 0.1 % |
| 80 % | 1.9 % | 2.0 % | 1.9 % |
| 60 % | 3.5 % | 3.5 % | 3.5 % |

- **Almost no trade-off:** the profit-maximising plan already serves 90-97 % of the demand on average
  (single seeds 86-99 %), and the ε range is only 2.5-2.9 pp wide on average (0-6.5 pp by seed; small
  networks: 9-17 pp). The largest loss of a single seed is 4.9 % (60 %). The synthetic demand is almost all
  profitable; real demand (Destatis 46131) or lower revenues would test the trade-off properly.
- Tight capacity mainly moves the whole range to the left (S_max 99.3 → 96.9 → 93.0 % at
  published / 80 % / 60 %).
- Mixed and inseparable give identical curves; intree serves about 0.3 pp less at P0 and earns
  about 0.7 % less, but has the same loss at the right end.
- Published capacities equal no yard limit here too: the maximal profit, the service at that point and
  the largest share that can be served (mixed) are identical with the real track counts, without
  them and without any yard limit, for all three seeds. (An earlier version compared the mean S_min of
  the seeds, 96.9 %, with seed 1 alone, 98.2 %.)
- One network with three demand sets, so these are not three independent networks.

## Data format

One folder per instance:

| File | Columns |
|---|---|
| `nodes.csv` | id, name, accumulation_time_h, transfer_time_h, classification_capacity, sorting_capacity, tracks (optional) |
| `categories.csv` | id, express (yes/no), car_cost_per_car_km |
| `demands.csv` | id, origin, destination, category, cars_per_day, time_limit_h, revenue (whole demand) |
| `service_classes.csv` | id, speed_kmh, max_cars |
| `services.csv` | origin, destination, class, mileage_km, train_cost (per train), max_frequency |

A blank cell means the source gives no value.

## Still to do

| Item | Source to use |
|---|---|
| RQ1 (German network), RQ2 and RQ3 with the elastic capacity belt (Decision 1) | option `penalty` of `solve`; penalty value and unit still to settle |
| RQ1 and RQ3 on the networks with 12-20 stations (proposal) | generated; add them to `INSTANCES`. The published capacities bind there, see Decision 3 |
| RQ2: rerun with the 12-station networks and 5 seeds per size, on one computer; sizes between 20 stations and the memory limit | `generate_instance.py`, `rq2_experiments.py` (`MAX_EXACT_X`, `gurobi.env`) |
| Track limit: tighten tracks alone, at fixed capacity | `rq1_experiments.py`, `set_tracks()` |
| RQ2 on the German network | add `german_V19_D80_seed1..3` to `rq2_experiments.py` |
| German network: real demand instead of the synthetic one (optional, the proposal says synthetic) | Destatis GENESIS 46131, then `build_german_instance.py` |
| German network: German train classes, costs and waiting times | sources still to find (now the base paper's values) |

## Decisions

1. **Yard capacity in the base paper:** yes, hard limits (6) and (7). Our contribution is to
   vary them, make them elastic and add the track limit (done: hard version of Xiao et al. 2020).
   For this case the proposal says the elastic "capacity belt" is used *instead* of the hard limit:
   done for RQ1 on the small networks (`rq1_elastic.py`). **Open:** the penalty's value and unit and
   the belt width (no source), and RQ1 on the German network, RQ2 and RQ3 with it.
2. **Baseline policy:** the paper compares mixed with both single policies (Table 15).
   We do the same; intree is the headline baseline.
3. **To confirm in the team:** the capacity-level definition (`"peak"` or `"station"`) and
   demand growth as extra shipments, both described under RQ1 experiments. The proposal says
   "80 % and 60 % of the yard throughput in the unconstrained solution"; read literally, that is
   `"station"`, while the results use `"peak"`. Its "100 % (no limit)" is our `published` level:
   solved without any yard limit, profit and service are the same (RQ1, 81 runs: every demand level,
   six small networks and the German one; largest profit difference 0.006 %). **Not on the networks
   with 12-20 stations:** without limits at least one yard lies above its published capacity in 7 of
   15 (up to 1.5 times), which costs up to 0.9 % of the profit (mixed, base demand). There, "no
   limit" and the reference plan have to be solved without yard limits.
4. **Open:** time limit per run and how the MIP gap is reported.
5. **Provisional, until the consultation with the professor and the team's agreement:** fractional
   trains for the main results of RQ1-RQ3, as in the base paper; whole trains as a check at base
   demand. Reason: whole trains solve in seconds on the small networks, but mostly not within 120 s
   on the German one, while all fractional runs are proven optimal. Known weakness: on the small
   networks the two settings disagree at base demand and tight capacity (RQ1, whole-trains check).
   The proposal also measures train load factors, which are always 1 with fractional trains: that
   part needs whole trains. There, at base demand, the load factor falls from 0.88 (published) to
   0.85 (60 % capacity, mixed, mean; lower in 6 of 6 small networks).
6. **Open:** the track limit in RQ1. `rq1_experiments.py` now runs with `TRACK_LIMIT = True` by
   default, and tracks tighten together with capacity; separating the two effects is still to do.
7. **Settled by the proposal:** the measure for RQ3 is the relative profit loss (P0 − Pε)/P0 at
   different ε thresholds (`rq3_experiments.py`). The loss for the same extra service
   (`rq3_equal_steps.py`) is kept as a second view.

## Work against the proposal

`AMORE_Proposal_Final.pdf`, Sections 3 and 4, against what is in this repository:

| Proposal | Here | Open |
|---|---|---|
| 5-6 yard example to validate by hand | Xin (2022), 5 stations, exact | - |
| Artificial networks, 12-20 nodes, 5 demand sets per size | networks with 12, 15 and 20 stations, 5 each (each seed is a new network with its demand); RQ1 and RQ3 so far on 8-10 stations, RQ2 on 10, 15 and 20 with 3 sets on the larger sizes | RQ1-RQ3 on the new networks |
| German network, 15-20 yards, synthetic demand | 19 yards, 3 demand sets | RQ2 |
| Service classes 160/20, 120/30, 80/50 | same | source: the base paper; the Xin (2022) example has five classes |
| 100 % (no limit), 80 %, 60 % of yard throughput | published (= no limit), 100 %, 80 %, 60 %, peak-scaled | Decision 3 |
| Elastic belt if the base model has hard capacity | RQ1 on the small networks, both versions; hard limits elsewhere | Decision 1 |
| Track limit, 200 cars per track | done | Decision 6 |
| Demand base, +25 %, +50 % | done | - |
| Single vs. mixed policy | intree and inseparable vs. mixed | - |
| RQ3: ε range, about five thresholds, 100 % and 60 % | done, plus 80 % and a 1 pp grid | medium network (see above) |
| Reclassifications, yard use, load factor, time, MIP gap | done; load factor only with whole trains | Decision 5 |
