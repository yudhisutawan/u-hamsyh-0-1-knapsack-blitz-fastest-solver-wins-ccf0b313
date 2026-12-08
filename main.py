# One file, stdlib only: the whole solver runs anywhere Python 3.13 runs.
# Speed here comes from picking the right exact method per case, never from
# approximating — every answer this file produces is the true optimum.
"""0/1 Knapsack Blitz -- exact solver, Python 3.13 stdlib only.

Reads one batch from /input/<id>.in, writes one answer per case to
/output/<id>.out.  Every case meets at least one of four bounds (with n the
number of usable items, i.e. weight <= W):

  (1) n * W           <= 2,000,000   -> DP over capacities
  (2) n * total value <= 2,000,000   -> DP over values
  (3) n <= 30                        -> meet in the middle / Pareto
  (4) total weight <= W              -> every usable item fits

Dispatch per case picks the cheapest exact method; a dominance-pruned
Pareto frontier is used whenever it is expected to stay small, because on
random data it is several times faster than a dense DP table, and it falls
back to a dense list-comprehension DP the moment the frontier grows dense.
Large batches first get an exact weight-class reduction (per weight w keep
only the top W//w values), which collapses the N=20000/W=60 shape.  For
n <= 30 with both DPs too expensive, Pareto runs with a state cap and
aborts to meet-in-the-middle when value tracks weight monotonically.
"""

import os
from bisect import bisect_right

INPUT_DIR = "/input"
OUTPUT_DIR = "/output"

INF = 10 ** 19


def _cap_dp(items, W):
    """Max value with capacity W.  dp[w] = best value using weight <= w.

    One list comprehension per item (zip over the shifted table); this is
    the fastest dense DP shape measured locally (beats an explicit reverse
    loop and map(max, ...) variants on n=250/W=4000 and n=150/W=8000).
    """
    dp = [0] * (W + 1)
    for wi, vi in items:
        dp[wi:] = [a if a > b + vi else b + vi for a, b in zip(dp[wi:], dp)]
    return dp[W]


def _val_dp(items, V, W):
    """Max value with total value V.  dp[v] = min weight achieving value v."""
    dp = [INF] * (V + 1)
    dp[0] = 0
    for wi, vi in items:
        if vi:
            dp[vi:] = [a if a < b + wi else b + wi for a, b in zip(dp[vi:], dp)]
    for v in range(V, -1, -1):
        if dp[v] <= W:
            return v
    return 0


def _pareto(items, W, cap=2048):
    """Dominance-pruned Pareto frontier.  states = sorted (weight, value)
    pairs, strictly increasing in both; a state is dropped when another
    state has <= weight and >= value.  Returns the best value, or None
    when the frontier grows past cap -- that happens when value tracks
    weight almost monotonically (e.g. value ~= weight/1000), where meet
    in the middle is faster than a frontier of 2**(n/2) states."""
    states = [(0, 0)]
    for wi, vi in items:
        new = [(w + wi, v + vi) for w, v in states if w + wi <= W]
        if not new:
            continue
        states = _merge_states(states, new)
        if len(states) > cap:
            return None
    return states[-1][1] if states else 0


def _pareto_switch(items, W):
    """Pareto frontier until it grows dense, then convert the frontier to
    a dense capacity-DP array and finish with _cap_dp's inner loop.  The
    conversion is exact: dp[x] = best frontier value with weight <= x."""
    thresh = 512 if W < 2048 else W // 4
    states = [(0, 0)]
    idx = 0
    n = len(items)
    while idx < n:
        wi, vi = items[idx]
        idx += 1
        new = [(w + wi, v + vi) for w, v in states if w + wi <= W]
        if not new:
            continue
        states = _merge_states(states, new)
        if len(states) > thresh:
            break
    else:
        return states[-1][1] if states else 0
    if W > 8000000:
        # Capacity array infeasible; keep going with the frontier.
        for wi, vi in items[idx:]:
            new = [(w + wi, v + vi) for w, v in states if w + wi <= W]
            if new:
                states = _merge_states(states, new)
        return states[-1][1] if states else 0
    dp = [0] * (W + 1)
    best = 0
    si = 0
    sl = len(states)
    for x in range(W + 1):
        while si < sl and states[si][0] <= x:
            best = states[si][1]
            si += 1
        dp[x] = best
    for wi, vi in items[idx:]:
        dp[wi:] = [a if a > b + vi else b + vi for a, b in zip(dp[wi:], dp)]
    return dp[W]


def _merge_states(A, B):
    """Merge two weight-sorted non-dominated state lists, pruning dominated
    states and collapsing equal weights to the best value."""
    merged = []
    i = j = 0
    la, lb = len(A), len(B)
    best = -1
    last_w = -1
    while i < la or j < lb:
        if j >= lb or (i < la and A[i][0] <= B[j][0]):
            w, v = A[i]
            i += 1
        else:
            w, v = B[j]
            j += 1
        if w == last_w:
            if v > merged[-1][1]:
                merged[-1] = (w, v)
                best = v
            continue
        if v > best:
            merged.append((w, v))
            best = v
            last_w = w
    return merged


def _mitm(items, W):
    """Meet in the middle for n <= 30: all subset sums of each half,
    right half sorted and dominance-pruned, binary search per left sum."""
    h = len(items) // 2
    left, right = items[:h], items[h:]

    def subsets(part):
        s = [(0, 0)]
        for wi, vi in part:
            s += [(w + wi, v + vi) for w, v in s if w + wi <= W]
        return s

    L = subsets(left)
    R = subsets(right)
    R.sort()
    rw = []
    rv = []
    best = -1
    for w, v in R:
        if v > best:
            rw.append(w)
            rv.append(v)
            best = v
    ans = 0
    for w, v in L:
        k = bisect_right(rw, W - w) - 1
        if k >= 0 and v + rv[k] > ans:
            ans = v + rv[k]
    return ans


def solve_one(nums, i, N, W):
    """Solve one case; nums holds the flat ints, i is the first item int.
    Returns (answer, next index).  Items heavier than W and items of
    value 0 can never help the maximum and are dropped."""
    items = []
    sum_w = 0
    sum_v = 0
    end = i + 2 * N
    while i < end:
        w = nums[i]
        v = nums[i + 1]
        i += 2
        if w <= W and v > 0:
            items.append((w, v))
            sum_w += w
            sum_v += v
    if not items:
        return 0, i
    if sum_w <= W:
        return sum_v, i
    n = len(items)
    if n >= 300:
        # Weight-class reduction (exact): in any optimal solution at most
        # W // w items of weight w can be taken, and they are the highest
        # valued ones of that weight.  This collapses the N=20000/W=60
        # shape (20000 items -> ~281 kept) from ~60 ms to ~2 ms of DP.
        by_w = {}
        for w, v in items:
            lst = by_w.get(w)
            if lst is None:
                by_w[w] = [v]
            else:
                lst.append(v)
        kept = []
        kept_w = 0
        kept_v = 0
        for w, vs in by_w.items():
            vs.sort(reverse=True)
            for v in vs[: W // w]:
                kept.append((w, v))
                kept_w += w
                kept_v += v
        items = kept
        n = len(items)
        if kept_w <= W:
            return kept_v, i
        sum_v = kept_v
    cap_cost = n * W
    val_cost = n * sum_v
    if n <= 30 and cap_cost > 200000 and val_cost > 200000:
        # Neither DP is cheap: Pareto frontier (fast when sparse), else
        # meet in the middle.
        ans = _pareto(items, W)
        if ans is None:
            ans = _mitm(items, W)
        return ans, i
    if val_cost < cap_cost // 2:
        return _val_dp(items, sum_v, W), i
    return _pareto_switch(items, W), i


def main():
    names = os.listdir(INPUT_DIR)
    name = names[0]
    with open(os.path.join(INPUT_DIR, name), "rb") as f:
        data = f.read()
    nums = list(map(int, data.split())) if data else []
    out = []
    if nums:
        t = nums[0]
        i = 1
        for _ in range(t):
            N = nums[i]
            W = nums[i + 1]
            i += 2
            ans, i = solve_one(nums, i, N, W)
            out.append(str(ans))
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    out_name = name[:-3] + ".out" if name.endswith(".in") else name + ".out"
    with open(os.path.join(OUTPUT_DIR, out_name), "w") as f:
        f.write("\n".join(out))
        if out:
            f.write("\n")


if __name__ == "__main__":
    main()

# End of solver. No third-party code, no network, no writes outside /output.
