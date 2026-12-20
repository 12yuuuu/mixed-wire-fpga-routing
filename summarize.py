#!/usr/bin/env python3
"""Summarize run_sweep.py results.

How the averages are taken (say this in the report):
  1. for each (architecture, circuit): arithmetic mean over the seeds that routed
     in both steps (seeds are random samples of the same quantity);
  2. geometric mean over the circuits (each circuit weighted equally, as in the handout [1]).
The "seed spread" columns are the standard deviation, over seeds, of the per-seed
geometric mean; they show how much CAD noise is left.
"vs P0" compares an architecture with P0_baseline on the same circuits and seeds,
with a 95% confidence interval over the circuits (t distribution).

Area-delay product (ADP) is given two ways, because the handout does not say which:
  ADP_route = routing area per tile x critical path delay
  ADP_tile  = (routing area per tile + logic block area) x critical path delay

Usage:
  python3 summarize.py --csv results/a4_results.csv --out results
Writes summary.csv, per_circuit.csv, tables.tex, and (if matplotlib is
installed) part1_quicklook.png.
"""
import argparse
import csv
import math
import os
import re
from collections import defaultdict

METRICS = [
    # key, column header, number format
    ("wmin", "Wmin", "{:.1f}"),
    ("w_low_stress", "W (1.3x)", "{:.1f}"),
    ("route_area_per_tile", "Routing area / tile", "{:.0f}"),
    ("crit_path_ns", "Delay (ns)", "{:.3f}"),
    ("clb_area", "Logic block area", "{:.0f}"),
    ("tile_area", "Tile area", "{:.0f}"),
    ("adp_route", "ADP_route (x1e3)", "{:.2f}"),
    ("adp_tile", "ADP_tile (x1e3)", "{:.2f}"),
]


def geomean(values):
    return math.exp(sum(math.log(v) for v in values) / len(values))


def mean(values):
    return sum(values) / len(values)


def stdev(values):
    if len(values) < 2:
        return 0.0
    m = mean(values)
    return math.sqrt(sum((v - m) ** 2 for v in values) / (len(values) - 1))


def natural_key(text):
    return [int(t) if t.isdigit() else t for t in re.split(r"(\d+)", text)]


def load(csv_path):
    """Rows of the results file; if a job was run again, only its newest row counts."""
    latest = {}
    with open(csv_path) as f:
        for row in csv.DictReader(f):
            latest[(row["experiment"], row["arch"], row["circuit"], row["seed"])] = row
    return list(latest.values())


def per_seed_values(row):
    area = float(row["route_area_per_tile"])
    delay = float(row["crit_path_ns"])
    clb_area = float(row["logic_area_total"]) / int(row["num_clb"])
    return {
        "wmin": float(row["wmin"]),
        "w_low_stress": float(row["w_low_stress"]),
        "route_area_per_tile": area,
        "crit_path_ns": delay,
        "clb_area": clb_area,
        "tile_area": area + clb_area,
        "adp_route": area * delay / 1e3,
        "adp_tile": (area + clb_area) * delay / 1e3,
    }


def summarize(rows):
    # data[(experiment, arch)][circuit][seed] = values
    data = defaultdict(lambda: defaultdict(dict))
    failed = defaultdict(list)
    for row in rows:
        key = (row["experiment"], row["arch"])
        if row["status"] == "ok":
            data[key][row["circuit"]][row["seed"]] = per_seed_values(row)
        else:
            failed[key].append(f"{row['circuit']}/seed{row['seed']}:{row['status']}")
    all_circuits = sorted({r["circuit"] for r in rows})

    summary, per_circuit = [], []
    for key in sorted(set(data) | set(failed), key=lambda k: (k[0], natural_key(k[1]))):
        circuits = data.get(key, {})
        result = {"experiment": key[0], "arch": key[1],
                  "circuits": f"{len(circuits)}/{len(all_circuits)}",
                  "seeds_dropped": len(failed.get(key, [])),
                  "dropped_list": " ".join(failed.get(key, []))}
        if not circuits:
            summary.append(result)
            continue
        # Step 1: mean over seeds for each circuit.
        circuit_means = {}
        for circuit, seeds in circuits.items():
            circuit_means[circuit] = {m: mean([v[m] for v in seeds.values()])
                                      for m, _, _ in METRICS}
            per_circuit.append(dict(experiment=key[0], arch=key[1], circuit=circuit,
                                    seeds=len(seeds), **circuit_means[circuit]))
        result["seeds"] = ",".join(sorted({s for seeds in circuits.values() for s in seeds},
                                          key=int))
        # Step 2: geometric mean over circuits.
        for m, _, _ in METRICS:
            result[m] = geomean([c[m] for c in circuit_means.values()])
        # Seed spread: geomean over circuits for each seed that routed on every circuit.
        common_seeds = set.intersection(*[set(s) for s in circuits.values()])
        for m in ("wmin", "route_area_per_tile", "crit_path_ns", "adp_tile"):
            per_seed = [geomean([circuits[c][s][m] for c in circuits]) for s in common_seeds]
            result[m + "_seed_sd"] = stdev(per_seed)
        result["complete"] = len(circuits) == len(all_circuits)
        summary.append(result)
    return summary, per_circuit


T975 = {1: 12.71, 2: 4.30, 3: 3.18, 4: 2.78, 5: 2.57, 6: 2.45, 7: 2.36, 8: 2.31, 9: 2.26,
        10: 2.23, 11: 2.20, 12: 2.18, 13: 2.16, 14: 2.14, 15: 2.13}


def add_baseline_ratio(summary, rows):
    """For an experiment with a P0_baseline, compare each architecture with P0 on the
    same circuits and the same seeds (paired), and give a 95% interval over circuits."""
    values = defaultdict(dict)  # (experiment, arch) -> {(circuit, seed): per-seed values}
    for row in rows:
        if row["status"] == "ok":
            values[(row["experiment"], row["arch"])][(row["circuit"], row["seed"])] = \
                per_seed_values(row)
    for r in summary:
        base = values.get((r["experiment"], "P0_baseline"))
        mine = values.get((r["experiment"], r["arch"]))
        if not base or not mine or "adp_tile" not in r:
            continue
        for metric in ("adp_tile", "adp_route"):
            logs = []
            for circuit in sorted({c for c, _ in mine}):
                seeds = [s for c, s in mine if c == circuit and (c, s) in base]
                if not seeds:
                    continue
                a = mean([mine[(circuit, s)][metric] for s in seeds])
                b = mean([base[(circuit, s)][metric] for s in seeds])
                logs.append(math.log(a / b))
            if len(logs) < 2:
                continue
            m, sd = mean(logs), stdev(logs)
            half = T975.get(len(logs) - 1, 1.96) * sd / math.sqrt(len(logs))
            r[metric + "_vs_P0_pct"] = 100 * (math.exp(m) - 1)
            r[metric + "_vs_P0_ci"] = (f"[{100 * (math.exp(m - half) - 1):+.1f}, "
                                       f"{100 * (math.exp(m + half) - 1):+.1f}]")


def print_table(summary):
    header = (["experiment/arch", "circuits", "seeds"] + [h for _, h, _ in METRICS]
              + ["ADP_tile vs P0 [95% CI]", "ADP_route vs P0", "dropped"])
    lines = [header]
    for r in summary:
        cells = [f"{r['experiment']}/{r['arch']}", r["circuits"], r.get("seeds", "")]
        cells += [fmt.format(r[m]) if m in r else "-" for m, _, fmt in METRICS]
        cells.append(f"{r['adp_tile_vs_P0_pct']:+.1f}% {r['adp_tile_vs_P0_ci']}"
                     if "adp_tile_vs_P0_pct" in r else "")
        cells.append(f"{r['adp_route_vs_P0_pct']:+.1f}%" if "adp_route_vs_P0_pct" in r else "")
        cells.append(str(r["seeds_dropped"]))
        lines.append(cells)
    widths = [max(len(str(line[i])) for line in lines) for i in range(len(header))]
    for i, line in enumerate(lines):
        print("  ".join(str(c).rjust(w) for c, w in zip(line, widths)))
        if i == 0:
            print("  ".join("-" * w for w in widths))
    for r in summary:
        if r.get("complete") is False:
            print(f"WARNING: {r['experiment']}/{r['arch']} has only {r['circuits']} circuits")


def write_csv(path, rows):
    if not rows:
        return
    fields = []
    for row in rows:
        for k in row:
            if k not in fields:
                fields.append(k)
    with open(path, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)
    print("wrote", path)


def write_latex(path, summary):
    """One booktabs table per experiment, ready to paste into the report."""
    columns = [("wmin", "$W_{min}$", "{:.1f}"),
               ("route_area_per_tile", "Routing area/tile (MWTA)", "{:.0f}"),
               ("crit_path_ns", "Delay (ns)", "{:.2f}"),
               ("tile_area", "Tile area (MWTA)", "{:.0f}"),
               ("adp_tile", "ADP ($10^3$ MWTA$\\cdot$ns)", "{:.1f}")]
    with open(path, "w") as f:
        f.write("% needs \\usepackage{booktabs}\n")
        for experiment in sorted({r["experiment"] for r in summary}):
            f.write(f"\n% ---- {experiment}\n\\begin{{tabular}}{{l" + "r" * len(columns) + "}\n")
            f.write("\\toprule\nArchitecture & " + " & ".join(c[1] for c in columns) + " \\\\\n")
            f.write("\\midrule\n")
            for r in summary:
                if r["experiment"] != experiment or "wmin" not in r:
                    continue
                name = r["arch"].replace("_", "\\_")
                f.write(name + " & " + " & ".join(fmt.format(r[k]) for k, _, fmt in columns)
                        + " \\\\\n")
            f.write("\\bottomrule\n\\end{tabular}\n")
    print("wrote", path)


def plot_part1(path, summary):
    """Quick-look plot of Part 1 (final report figures can be made from summary.csv)."""
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
    except ImportError:
        print("matplotlib not found: skipped the Part 1 plot")
        return
    points = []
    for r in summary:
        match = re.fullmatch(r"sparse_L(\d+)", r["arch"])
        if r["experiment"] == "part1" and match and "wmin" in r:
            points.append((int(match.group(1)), r))
    if len(points) < 2:
        return
    points.sort()
    lengths = [p[0] for p in points]
    panels = [("wmin", "Minimum channel width (tracks)"),
              ("route_area_per_tile", "Routing area per tile (MWTA)"),
              ("crit_path_ns", "Critical path delay (ns)")]
    plt.rcParams.update({"font.size": 9, "axes.labelsize": 9, "xtick.labelsize": 7,
                         "ytick.labelsize": 7, "axes.spines.top": False,
                         "axes.spines.right": False})
    fig, axes = plt.subplots(1, 3, figsize=(7.0, 2.3), constrained_layout=True)
    for ax, (key, label), letter in zip(axes, panels, "abc"):
        values = [p[1][key] for p in points]
        errors = [p[1].get(key + "_seed_sd", 0.0) for p in points]
        ax.errorbar(lengths, values, yerr=errors, marker="o", color="#2b5d8a",
                    capsize=2, linewidth=1.2, markersize=4)
        ax.set_xscale("log", base=2)
        ax.set_xticks(lengths)
        ax.set_xticklabels([str(n) for n in lengths])
        ax.set_xlabel("Wire length (tiles)")
        ax.set_ylabel(label)
        ax.margins(0.08)
        ax.set_title(letter, loc="left", fontweight="bold", fontsize=10)
    fig.savefig(path, dpi=300)
    print("wrote", path, "(error bars: +-1 SD over seeds of the 8-circuit geomean)")


def main():
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--csv", default="results/a4_results.csv")
    parser.add_argument("--out", default="results")
    args = parser.parse_args()

    rows = load(args.csv)
    summary, per_circuit = summarize(rows)
    add_baseline_ratio(summary, rows)
    print_table(summary)
    os.makedirs(args.out, exist_ok=True)
    write_csv(os.path.join(args.out, "summary.csv"), summary)
    write_csv(os.path.join(args.out, "per_circuit.csv"), per_circuit)
    write_latex(os.path.join(args.out, "tables.tex"), summary)
    plot_part1(os.path.join(args.out, "part1_quicklook.png"), summary)


if __name__ == "__main__":
    main()
