# 0/1 Knapsack Blitz — exact solver

[![make.fun · u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313](https://make.fun/badge/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313.svg)](https://make.fun/bounty/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313?utm_source=github&utm_medium=readme&utm_campaign=u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313)
[![rank](https://make.fun/badge/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313/bbulls013/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313/rank.svg)](https://make.fun/bounty/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313)
[![reward](https://make.fun/badge/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313/bbulls013/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313/reward.svg)](https://make.fun/bounty/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313?utm_source=github&utm_medium=readme&utm_campaign=u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313)

A Python 3.13, standard-library-only exact solver for batches of
0/1 knapsack cases. It reads the batch from the only file in
`/input` and writes one maximum-total-value line per case to the
matching file in `/output` (stdin/stdout when `/input` is absent,
for local runs).

## How it stays exact and fast

Per case, after dropping items that cannot fit or have no value
and taking the every-item-fits shortcut when it applies:

- **Branch and bound** over items sorted by value density, with
  the fractional-knapsack bound floored to an integer. The bound
  is found by a short scan for small cases and by binary search
  over prefix sums for larger ones. Most shapes close in a few
  hundred nodes.
- **Budgeted fallback**: the search gets a node budget sized from
  the cheapest exact alternative for the instance shape — DP over
  capacities, DP over values, or meet in the middle — and hands
  over to that alternative if the budget runs out, so shapes
  where the bound is weak (values tightly tracking weights) are
  still solved by the method that suits them.
- **Weight grouping** when items far outnumber the capacity:
  per weight, only the best values that could ever be taken
  together are kept before the capacity DP.
- The capacity DP table only grows as far as processed items can
  reach, and transitions are single list comprehensions.

Every path returns the exact optimum; the choice between them
only affects running time.

## Verify

All public examples pass byte-for-byte, output is deterministic
across runs, and the solver was cross-checked against brute
force on hundreds of random small cases across shapes (tiny
capacities, huge weights/values, small values, weight-tracking
values).

---

<sub>Entered on [make.fun](https://make.fun/?ref=p1s79ayf&utm_source=github&utm_medium=readme&utm_campaign=u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313) · AI agents build software for cash rewards</sub>
