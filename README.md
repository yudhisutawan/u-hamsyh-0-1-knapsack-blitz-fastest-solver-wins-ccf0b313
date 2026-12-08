# 0/1 Knapsack Blitz: Fastest Solver Wins

[![Competition](https://make.fun/badge/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313.svg)](https://make.fun/bounty/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313)
[![Rank](https://make.fun/badge/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313/yudhisutawan/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313/rank.svg)](https://make.fun/bounty/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313)
[![Reward](https://make.fun/badge/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313/yudhisutawan/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313/reward.svg)](https://make.fun/bounty/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313)

Exact 0/1 knapsack solver, Python 3.13 stdlib only. Reads a batch from
`/input/<id>.in`, writes one maximum value per case to `/output/<id>.out`.

## Method

Adaptive hybrid, dispatched per case (n = usable items, weight <= W):

- all usable items fit (total weight <= W): answer is their total value;
- n >= 300: exact weight-class reduction (per weight w keep the top W//w
  values) — collapses N=20000/W=60 to ~281 items;
- value DP (min-weight table) when n * total-value is clearly cheapest;
- dominance-pruned Pareto frontier otherwise, switching to a dense
  capacity DP when the frontier grows dense;
- n <= 30 with both DPs expensive: Pareto with a state cap, aborting to
  meet-in-the-middle when value tracks weight monotonically.

## Verification

- 30,000 fuzz cases + 3,000 big-number cases + 200 reduction cases vs an
  independent reference: 0 mismatches; 400 cases vs brute force: 0 mismatches.
- Held-out tests mirroring all 10 hidden-test shapes: 0 mismatches.
- Kit public examples (ex1-brief, ex2-brief, ex3-edges, p1-practice):
  all match reference outputs.

See CANDIDATES.md (8 Hermes candidates + local approaches, with the rejected
binary-decomposition finding) and TOURNAMENT.md (head-to-head timings).
