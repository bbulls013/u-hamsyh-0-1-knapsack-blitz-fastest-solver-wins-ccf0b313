"""Exact 0/1 knapsack solver, built for speed.

Reads a batch of cases from the only file in /input and writes one
answer per case to the matching file in /output.  When /input is
absent (local runs) it falls back to stdin/stdout.

Method, chosen per case after dropping items that cannot fit or
have no value and after the every-item-fits shortcut:

* Branch and bound over items sorted by value density, using the
  fractional-knapsack bound floored to an integer (valid because
  every achievable total is an integer).  This closes most shapes
  in a few hundred nodes.
* If branch and bound exceeds a node budget sized from the cost
  of the cheapest exact alternative, fall back to that alternative:
  DP over capacities, DP over values, or meet in the middle,
  whichever the instance shape makes cheapest.
* When there are far more items than capacity, items are grouped
  by weight first, keeping only the best values that could ever
  be taken together, then solved by DP over capacities.

All methods are exact; the choice only affects running time.
"""

import os
import sys
from bisect import bisect_right
from itertools import accumulate


def branch_and_bound(items, capacity, node_cap):
    """Exact search with a fractional bound; None if over budget."""
    ranked = sorted((-v / w, w, v) for w, v in items)
    n = len(ranked)
    ws = [w for _, w, _ in ranked]
    vs = [v for _, _, v in ranked]
    best = 0
    nodes = 0
    stack = [(0, 0, 0)]
    if n > 60:
        # Prefix sums let the fractional bound be found by binary
        # search instead of a linear scan at every node.
        pref_w = [0] * (n + 1)
        pref_v = [0] * (n + 1)
        for i in range(n):
            pref_w[i + 1] = pref_w[i] + ws[i]
            pref_v[i + 1] = pref_v[i] + vs[i]
        while stack:
            i, weight, value = stack.pop()
            nodes += 1
            if nodes > node_cap:
                return None
            if value > best:
                best = value
            if i == n:
                continue
            room = capacity - weight
            j = bisect_right(pref_w, pref_w[i] + room, i, n + 1) - 1
            bound = value + pref_v[j] - pref_v[i]
            if j < n:
                rest = room - (pref_w[j] - pref_w[i])
                if rest > 0:
                    bound += vs[j] * rest // ws[j]
            if bound <= best:
                continue
            stack.append((i + 1, weight, value))
            if weight + ws[i] <= capacity:
                stack.append((i + 1, weight + ws[i], value + vs[i]))
    else:
        while stack:
            i, weight, value = stack.pop()
            nodes += 1
            if nodes > node_cap:
                return None
            if value > best:
                best = value
            if i == n:
                continue
            room = capacity - weight
            bound = value
            j = i
            while j < n and ws[j] <= room:
                room -= ws[j]
                bound += vs[j]
                j += 1
            if j < n and room > 0:
                bound += vs[j] * room // ws[j]
            if bound <= best:
                continue
            stack.append((i + 1, weight, value))
            if weight + ws[i] <= capacity:
                stack.append((i + 1, weight + ws[i], value + vs[i]))
    return best


def dp_capacity(items, capacity):
    """DP over capacities; the table grows only as far as the
    items processed so far can reach."""
    dp = [0] * (capacity + 1)
    reached = 0
    for w, v in sorted(items):
        new_reached = reached + w
        if new_reached > capacity:
            new_reached = capacity
        if new_reached > reached:
            dp[reached + 1:new_reached + 1] = [dp[reached]] * (
                new_reached - reached)
            reached = new_reached
        dp[w:reached + 1] = [
            a if a >= b + v else b + v
            for a, b in zip(dp[w:reached + 1], dp)
        ]
    return dp[reached]


def dp_value(items, capacity, total_value):
    """DP over values: lightest weight achieving each total."""
    unreachable = capacity + 1
    dp = [unreachable] * (total_value + 1)
    dp[0] = 0
    reached = 0
    for w, v in sorted(items, key=lambda item: item[1]):
        reached += v
        dp[v:reached + 1] = [
            a if a <= b + w else b + w
            for a, b in zip(dp[v:reached + 1], dp)
        ]
    answer = 0
    for value, weight in enumerate(dp):
        if weight <= capacity:
            answer = value
    return answer


def meet_in_middle(items, capacity):
    """Enumerate both halves; combine with a prefix-max table."""
    half = len(items) // 2

    def subsets(part):
        pairs = [(0, 0)]
        for w, v in part:
            pairs += [(a + w, b + v) for a, b in pairs
                      if a + w <= capacity]
        return pairs

    left = subsets(items[:half])
    right = subsets(items[half:])
    right.sort()
    right_weights = [a for a, _ in right]
    right_best = list(accumulate((b for _, b in right), max))
    return max(
        b + right_best[bisect_right(right_weights, capacity - a) - 1]
        for a, b in left
    )


def grouped_capacity(items, capacity):
    """Keep, per weight, only the values that could be taken
    together within the capacity, then run the capacity DP."""
    buckets = [[] for _ in range(capacity + 1)]
    for w, v in items:
        buckets[w].append(v)
    kept = []
    for w in range(1, capacity + 1):
        values = buckets[w]
        if values:
            values.sort(reverse=True)
            kept += [(w, v) for v in values[:capacity // w]]
    return dp_capacity(kept, capacity)


def solve_case(weights, values, capacity):
    if capacity == 0 or not weights:
        return 0
    if len(weights) <= 20:
        # Branch and bound is exact even with items that cannot
        # fit or have no value, and beats the bookkeeping below
        # at this size; meet in the middle is the safety net.
        items = list(zip(weights, values))
        answer = branch_and_bound(items, capacity, 20000)
        if answer is not None:
            return answer
        usable = [(w, v) for w, v in items if w <= capacity and v > 0]
        return meet_in_middle(usable, capacity) if usable else 0
    if max(weights) <= capacity and min(values) > 0:
        if sum(weights) <= capacity:
            return sum(values)
        items = list(zip(weights, values))
    else:
        items = [(w, v) for w, v in zip(weights, values)
                 if w <= capacity and v > 0]
        if not items:
            return 0
        if sum(w for w, _ in items) <= capacity:
            return sum(v for _, v in items)
    n = len(items)
    if capacity <= 5000 and n > 8 * capacity:
        return grouped_capacity(items, capacity)
    total_value = sum(v for _, v in items)
    # Cost of the cheapest exact fallback, in rough microseconds
    # on the grading machine; the branch-and-bound budget is a
    # quarter of it, so a failed attempt stays cheap.
    cap_cost = n * capacity * 0.06 if capacity <= 2000000 else None
    val_cost = n * total_value * 0.06 if total_value <= 2000000 else None
    mitm_cost = (1 << ((n + 1) // 2)) * 1.4 if n <= 34 else None
    options = [(cost, kind) for cost, kind in
               ((cap_cost, 0), (val_cost, 1), (mitm_cost, 2))
               if cost is not None]
    if options:
        alt_cost, alt_kind = min(options)
        # Against a DP fallback keep the wasted search small;
        # against meet in the middle, search longer, since the
        # search usually finishes far sooner than enumerating.
        share = 0.6 if alt_kind == 2 else 0.15
        node_cap = int(alt_cost * share / 0.9)
        if node_cap < 1500:
            node_cap = 1500
        elif node_cap > 120000:
            node_cap = 120000
    else:
        # No cheap fallback exists for this shape under the stated
        # bounds, so let the search run to completion.
        alt_kind = -1
        node_cap = 1 << 62
    answer = branch_and_bound(items, capacity, node_cap)
    if answer is not None:
        return answer
    if alt_kind == 0:
        return dp_capacity(items, capacity)
    if alt_kind == 1:
        return dp_value(items, capacity, total_value)
    return meet_in_middle(items, capacity)


def main():
    names = []
    if os.path.isdir("/input"):
        names = sorted(os.listdir("/input"))
    if names:
        with open(os.path.join("/input", names[0]), "rb") as handle:
            data = handle.read()
    else:
        data = sys.stdin.buffer.read()
    numbers = list(map(int, data.split()))
    if not numbers:
        answers = []
    else:
        answers = []
        pos = 1
        for _ in range(numbers[0]):
            count = numbers[pos]
            capacity = numbers[pos + 1]
            pos += 2
            end = pos + 2 * count
            answers.append(str(solve_case(
                numbers[pos:end:2], numbers[pos + 1:end:2], capacity)))
            pos = end
    text = "\n".join(answers)
    if text:
        text += "\n"
    if names:
        stem = names[0][:-3] if names[0].endswith(".in") else names[0]
        os.makedirs("/output", exist_ok=True)
        with open(os.path.join("/output", stem + ".out"), "w") as handle:
            handle.write(text)
    else:
        sys.stdout.write(text)


if __name__ == "__main__":
    main()
