#!/usr/bin/env python3
"""Part 3 statistics: how sure is each candidate's gain over the baseline?

For each Part 3 candidate and the baseline (P0 = the given sparse-crossbar file),
on the circuits and seeds that both have:
  a_i, b_i = mean over seeds of the candidate's / baseline's value on circuit i
  d_i      = ln(a_i / b_i)
  change   = exp(mean d) - 1 = (geometric mean of a) / (geometric mean of b) - 1

and for the area-delay product (ADP, tile area x critical path delay):
  95% confidence interval from Student's t with n - 1 degrees of freedom,
  one-sided p-value of the t-test, and the exact sign-flip test
  (no normal assumption; with n = 8 circuits its smallest p is 1/256).

Tile area = routing area per tile + logic block area (total logic area / number of clbs).

Usage:  python3 analysis/significance.py [results/a4_results.csv] [--candidate R2_L2n50_L4n35_L4u15]
Needs only the Python 3 standard library.
"""
import argparse
import csv
import itertools
import math
import os
import statistics

HERE = os.path.dirname(os.path.abspath(__file__))
BASE = "P0_baseline"
# two-sided 97.5% quantiles of Student's t (n - 1 = 1..12)
T975 = {1: 12.706, 2: 4.303, 3: 3.182, 4: 2.776, 5: 2.571, 6: 2.447, 7: 2.365, 8: 2.306,
        9: 2.262, 10: 2.228, 11: 2.201, 12: 2.179}


def t_sf(t, df):
    """P(T >= t) for Student's t, by numerical integration of the density (df small)."""
    c = math.gamma((df + 1) / 2) / (math.sqrt(df * math.pi) * math.gamma(df / 2))
    f = lambda x: c * (1 + x * x / df) ** (-(df + 1) / 2)
    a, b, n = abs(t), abs(t) + 200.0, 200000
    h = (b - a) / n
    s = f(a) + f(b) + sum((4 if k % 2 else 2) * f(a + k * h) for k in range(1, n))
    tail = s * h / 3
    return tail if t >= 0 else 1 - tail


def load(path):
    rows = {}
    for r in csv.DictReader(open(path)):
        if r["experiment"] != "part3":
            continue
        rows[(r["arch"], r["circuit"], r["seed"])] = r   # newest row of a job wins
    out = {}
    for (arch, c, s), r in rows.items():
        if r["status"] != "ok":
            continue
        logic = float(r["logic_area_total"]) / float(r["num_clb"])
        route = float(r["route_area_per_tile"])
        delay = float(r["crit_path_ns"])
        out[(arch, c, s)] = {"wmin": float(r["wmin"]), "tile": route + logic, "delay": delay,
                             "adp": (route + logic) * delay, "adp_route": route * delay}
    return out


def compare(data, cand):
    keys = [(c, s) for (a, c, s) in data if a == cand and (BASE, c, s) in data]
    circuits = sorted({c for c, _ in keys})
    res = {}
    for m in ("wmin", "tile", "delay", "adp", "adp_route"):
        d = []
        for c in circuits:
            seeds = [s for cc, s in keys if cc == c]
            a = statistics.mean(data[(cand, c, s)][m] for s in seeds)
            b = statistics.mean(data[(BASE, c, s)][m] for s in seeds)
            d.append(math.log(a / b))
        res[m] = d
    return circuits, res


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("csv", nargs="?", default=os.path.join(HERE, "..", "results", "a4_results.csv"))
    ap.add_argument("--candidate", default="R2_L2n50_L4n35_L4u15")
    args = ap.parse_args()
    data = load(args.csv)
    cands = sorted({a for (a, _, _) in data if a != BASE})
    pct = lambda d: 100 * (math.exp(statistics.mean(d)) - 1)

    print(f"{'candidate':<38}{'Wmin':>7}{'tile':>7}{'delay':>7}{'ADP':>7}   {'95% CI':<16}{'p (t)':>8}"
          f"{'ADP route':>10}")
    rows = []
    for cand in cands:
        circuits, r = compare(data, cand)
        d = r["adp"]
        n = len(d)
        m, s = statistics.mean(d), statistics.stdev(d)
        h = T975[n - 1] * s / math.sqrt(n)
        t = m / (s / math.sqrt(n))
        p = 1 - t_sf(t, n - 1) if t < 0 else t_sf(t, n - 1)
        ci = f"[{100 * (math.exp(m - h) - 1):+.1f}, {100 * (math.exp(m + h) - 1):+.1f}]"
        rows.append((cand, pct(d), p))
        print(f"{cand:<38}{pct(r['wmin']):>+7.1f}{pct(r['tile']):>+7.1f}{pct(r['delay']):>+7.1f}"
              f"{pct(d):>+7.1f}   {ci:<16}{p:>8.4f}{pct(r['adp_route']):>+10.1f}")

    # Detailed test of one candidate
    circuits, r = compare(data, args.candidate)
    d = r["adp"]
    n = len(d)
    m, s = statistics.mean(d), statistics.stdev(d)
    t = m / (s / math.sqrt(n))
    T = sum(d)
    absd = [abs(x) for x in d]
    flips = sum(1 for e in itertools.product((-1, 1), repeat=n)
                if sum(ei * ai for ei, ai in zip(e, absd)) <= T + 1e-12)
    print(f"\n{args.candidate} vs. {BASE} on {n} circuits:")
    for c, x in zip(circuits, d):
        print(f"  {c:<10} ADP change {100 * (math.exp(x) - 1):+6.1f}%")
    print(f"  mean d = {m:.4f}, s = {s:.4f}, t = {t:.2f}, one-sided p (t-test) = {1 - t_sf(t, n - 1):.4f}")
    print(f"  exact sign-flip test: p = {flips}/{2 ** n} = {flips / 2 ** n:.4f}")
    m_tests = len(cands)
    print(f"  Bonferroni over {m_tests} candidates: needs p <= {0.05 / m_tests:.4f}; "
          f"passing (t-test): {', '.join(c for c, _, p in rows if p <= 0.05 / m_tests and _ < 0) or 'none'}")


if __name__ == "__main__":
    main()
