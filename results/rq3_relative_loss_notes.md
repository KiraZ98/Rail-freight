# RQ3: relative profit loss on a common ε grid (preliminary)

Nier He, branch `rq3-nier`, 30 Nov 2026; corrected when merged, 1 Dec 2026 (see the end). Six small networks (the paper's case and
`random_V10_S80_D40_seed1..5`) and the German network (`german_V19_D80_seed1..3`).

## What was done

`rq3_relative_loss.py` computes the proposal's measure of the profit–service trade-off,
(P0 − Pε)/P0 (proposal, Section 4). For every instance, capacity level and policy (one curve):

1. maximise profit without ε → P0 and its service share S_min (left end of the curve)
2. maximise the cars served (all costs 0, revenue = cars, as in `check_rq3_ceilings.py`) →
   S_max (right end)
3. maximise profit with `served ≥ ε × total demand` for ε on one common grid per instance
   (one percentage point apart), so all curves are solved at the same ε values

Two losses per point: `loss_own` = (P0 − Pε)/P0 with the curve's own P0 (the proposal's
measure) and `loss_ref` = (P0_ref − Pε)/P0_ref with P0_ref = mixed policy at published
capacities (also counts what the capacity level and the policy cost).

**Same scenarios as RQ1.** The script imports `CAPACITY_LEVELS`, `set_capacity`, `set_tracks`,
`level_name`, `INTEGER_TRAINS`, `TRACK_LIMIT` and `CAPACITY_REFERENCE` from
`rq1_experiments.py`, so it always uses RQ1's current settings. Other settings for the open
decisions are chosen on the command line:

```bash
python rq3_relative_loss.py                      # as RQ1: fractional, track limit, peak
python rq3_relative_loss.py --tracks off
python rq3_relative_loss.py --trains whole
python rq3_relative_loss.py --scaling station
python rq3_compare_settings.py                   # all settings side by side
```

Result files carry the setting in their name, e.g. `rq3_relative_loss_runs_fractional_tracks_peak.csv`.

## Checks

- S_max equals the exact ceilings of `check_rq3_ceilings.py` (difference 0).
- All ε runs of all five settings are optimal (about 4,300 runs, none stopped by the time limit).
- **Published = no yard limit on the small networks.** Every plan on the no-limit curves
  (314 plans, all policies) fits the published capacities; the busiest station uses at most
  50 %. So "published" gives exactly the results of the proposal's "100 % (no limit)".
  Checked on the German network at the merge: the same holds there (see below).

## Main results (RQ1's current setting: fractional trains, track limit, peak scaling)

Mean of the six instances. "Common highest ε" = the highest grid ε that every curve of an
instance reaches (37, 15, 42, 29, 35 and 65 %).

| Capacity | S_min (mixed / intree / insep.) | S_max | (P0 − Pε)/P0 at common highest ε |
|---|---|---|---|
| published | 36.4 / 35.2 / 36.5 % | 51.1 / 49.8 / 53.8 % | 7.9 / 8.7 / 6.0 % |
| 100 % | 36.4 / 35.2 / 36.5 % | 47.0 / 45.9 / 47.7 % | 8.7 / 9.7 / 7.0 % |
| 80 % | 32.3 / 32.7 / 32.4 % | 42.9 / 42.8 / 43.4 % | 24.1 / 30.2 / 20.5 % |
| 60 % | 28.9 / 28.9 / 28.9 % | 37.9 / 37.9 / 38.1 % | 83.8 / 85.7 / 83.3 % |

Profit lost already without a service requirement, (P0_ref − P0)/P0_ref: 0 / 2.7 / −2.0 %
at published, 7.5 / 8.2 / 7.1 % at 80 %, 15.5 / 15.9 / 15.5 % at 60 %.

## Against the proposal's expectations

(Wording: shortened from the LaTeX draft of the proposal, 2 Nov. The draft of 31 Oct expects the
profit lost per extra share of demand to rise sharply instead.)

1. *The relative profit loss rises sharply under tight yard capacity*: **supported at the common ε**,
   about 8 % → 24 % → 84 % (published → 80 % → 60 %, mixed; medians 5, 29 and 60 %). But the
   common ε lies 0.8 pp above the own plan at published capacities and 8.3 pp at 60 %. For the same
   extra service (`rq3_equal_steps.py`) the median loss grows only from 1.4 to 4.2 % (+2 pp, six
   networks) or from 4.1 to 8.0 % (+4 pp, four networks); it is sharp in two networks (seeds 2, 4).
2. *…and is smaller for mixed blocking than for a single policy*: **half supported, on average.**
   On average mixed loses less than intree at every capacity level and inseparable loses least.
   Mixed and intree differ in 2 of 6 networks at every level and tie in the others.
   The policy gap is largest at 80 % (24.1 / 30.2 / 20.5 %; almost only seed 2, 36 / 71 / 36 %)
   and nearly vanishes at 60 %.

## Do the conclusions depend on the open decisions?

(P0 − Pε)/P0 at the common highest ε, mixed / intree / inseparable, %:

| Capacity | fractional | **fractional + tracks (RQ1)** | whole | whole + tracks | fractional + tracks, station |
|---|---|---|---|---|---|
| published | 8 / 9 / 6 | **8 / 9 / 6** | 13 / 15 / 12 | 8 / 10 / 7 | 0 / 0 / 0 |
| 100 % | 10 / 11 / 8 | **9 / 10 / 7** | 17 / 18 / 14 | 12 / 13 / 10 | 0 / 0 / 0 |
| 80 % | 28 / 31 / 22 | **24 / 30 / 21** | 34 / 36 / 28 | 21 / 23 / 20 | 0 / 0 / 1 |
| 60 % | 64 / 70 / 64 | **84 / 86 / 83** | 127 / 135 / 81 | 76 / 77 / 73 | 19 / 19 / 19 |

- **With peak scaling, both conclusions (at the common ε, on average) hold in all four settings**
  (trains and track limit do not change them). Inseparable ≤ mixed ≤ intree everywhere; the closest case is whole
  trains + tracks at 80 % (21.3 / 23.2 / 20.1 %).
- **The 60 % numbers are not robust** (64 % to 127 %). The common highest ε is usually the
  right end of the 60 % curve, where the curve is steepest, so small changes move the number a
  lot. Report 60 % as "close to the ceiling". The 80 % numbers are steadier, but there the gap
  between mixed and intree comes mostly from one network (seed 2).
- **Station scaling + track limit behaves very differently.** Even "100 %" cannot carry the
  reference plan (it loses 12–45 % of its profit): S_min falls to 24 % (published: 36 %) and S_max from 54 % to 25 / 18 / 11 %
  at 100 / 80 / 60 %. Cause: station scaling gives every yard exactly its reference throughput,
  and tracks = floor(capacity / 76) then bind before the capacity does: at 100 % 12 of the 58
  stations get no track and 16 only one (peak scaling: none and one). Without the track limit the
  reference plan fits. The zeros
  in that column only mean the common ε lies below the other levels' S_min. This also affects
  RQ1 if the team chooses station scaling with the track limit.

## German network (19 yards, 1026 services, 80 demands, seeds 1–3)

```bash
python rq3_relative_loss.py --network german --grid 0.005
```

Set up as `rq1_german.py`: fractional trains, peak scaling, track limit with the real track
counts (Bundestag), fixed at every capacity level, 120 s per run. ε step 0.5 pp, because the
ε ranges are narrow. 227 ε runs, all optimal. Files `rq3_relative_loss_*_german_fractional_tracks_peak.*`.

Mean of the three seeds, mixed / intree / inseparable:

| Capacity | S_min | S_max | (P0 − Pε)/P0 at the curve's own S_max | (P0_ref − P0)/P0_ref |
|---|---|---|---|---|
| published | 96.9 / 96.6 / 96.9 % | 99.3 % | 0.1 / 0.1 / 0.1 % | 0.0 / 0.7 / 0.0 % |
| 100 % | 96.9 / 96.6 / 96.9 % | 99.3 % | 0.1 / 0.1 / 0.1 % | 0.0 / 0.7 / 0.0 % |
| 80 % | 94.3 / 93.9 / 94.3 % | 96.9 % | 1.9 / 2.0 / 1.9 % | 0.9 / 1.6 / 0.9 % |
| 60 % | 90.2 / 89.8 / 90.2 % | 93.0 % | 3.5 / 3.5 / 3.5 % | 3.2 / 3.9 / 3.2 % |

- **Almost no trade-off.** The profit-maximising plan already serves 90–97 % of the demand on average,
  and the ε range is only 2.5–2.9 pp wide on average (0–6.5 pp by seed; small networks: 9–17 pp).
  Serving everything that can be served costs up to 3.5 % of the profit on average and at most
  4.9 % for one seed (small networks: often more than the whole profit).
  Reason: the synthetic demand (base-paper recipe on long German distances) is almost all
  profitable, so profit and service hardly conflict.
- **Expectation 1 holds in direction, not in size:** the loss at the ceiling grows from 0.1 %
  to 1.9 % to 3.5 % as capacity tightens; capacity mainly moves the whole range to the left
  (S_max 99 → 97 → 93 %).
- **Expectation 2 does not hold:** mixed and inseparable give identical curves; intree serves
  about 0.3 pp less at P0 and earns 0.7–0.8 pp less, but its loss at the ceiling is the same.
- The common-highest-ε comparison used for the small networks lies below most curves' S_min
  here (all losses 0), so the German results use each curve's own S_max instead.
- Published = no limit here too: for all three seeds, the maximal profit, the service at that point
  and the largest share that can be served (mixed policy) are identical with the real track counts,
  without them and without any yard limit (profits solved with MIP gap 1e-7). Seed 1 serves 98.2 % at its profit maximum in all three cases; 96.9 % is the
  mean of the three seeds.
- The frontiers are flat and drop only at the very end (last 0.5–1 pp of service).

## Caveats

- Six small networks (8–10 stations) and three demand seeds of the German network; the German
  demand is synthetic, so its near-absence of a trade-off may not hold for real demand.
- Many curves end with negative profit: the last points of service cost more than the whole profit.
- Base demand only; demand is synthetic; costs and revenues in the base paper's CNY units.

## Questions for the team (Wednesday)

1. Track limit in the main results (Decision 6)? RQ3 follows RQ1, now on.
2. Fractional or whole trains (Decision 5)? RQ3 is at base demand and tight capacity, where
   whole and fractional trains are known to disagree; the table above is the check.
3. Peak or station scaling (Decision 3)? Station scaling together with the track limit makes
   even the 100 % level infeasible for the reference plan: intended?
4. The proposal defines 100 % as "no limit"; RQ1 uses "published". On the small networks they
   are identical (checked); OK to state this in the report?
5. The proposal says an elastic capacity belt replaces hard limits if the base model has them;
   we use hard limits (Decision 1). Explain in the report?
6. RQ3 on the German network: time limit per run (Decision 4)?
7. How to merge `rq3-nier` (collaborator access and a PR?), and who updates the RQ3 part of
   the README; keep `rq3_experiments.py`?

8. German network: the synthetic demand leaves almost no profit–service trade-off. Is that
   acceptable for RQ3, or should RQ3 use real demand (Destatis 46131) or lower revenues?

## Next

Write the RQ3 section of the report once the team has chosen the settings.

## Corrections at the merge (1 Dec 2026)

46 ε runs on the small networks and 6 on the German one were solved again with `model.py` and the RQ1
scenario rules: no differences. Changed in this file:

1. German network: the track counts do not bind at published capacities. The earlier comparison set
   the mean of three seeds (96.9 %) against seed 1 alone (98.2 %).
2. Expectation 1: the result at the common ε is kept; `rq3_equal_steps.py` and
   `rq3_equal_steps_fractional_tracks_peak.csv` add the loss for the same extra service.
3. Expectation 2 and the advice to compare at 80 %: how many networks drive the averages.
4. German ranges and costs: averages and single seeds are told apart.
5. `rq3_compare_settings.py` skips the German files, which use another comparison point.
