#!/usr/bin/env python3
"""Run VPR and save one result row per (arch, circuit, seed).

For every job it follows the handout's two steps:
  1. run VPR with no channel width -> minimum channel width (Wmin)
  2. run VPR again at 1.3 x Wmin, rounded to the nearest even number (low-stress routing)
     -> routing area per tile, critical path delay, logic block area

Architectures with a sparse crossbar (they have "pin0_mux" in the file) get the
handout's extra options: --flat_routing on --max_router_iterations 200.

Results are added to a CSV file as each job ends, so you can stop (Ctrl-C) and
start again: jobs already in the CSV are skipped.

Example:
  python3 run_sweep.py --vpr ~/vtr/vpr/vpr --bench ../a4_benchmarks \\
      --archs archs/part1/*.xml archs/part3/*.xml --seeds 1 2 3 4 5 --seeds-for part3=1,2
"""
import argparse
import csv
import glob
import gzip
import hashlib
import os
import re
import shutil
import signal
import subprocess
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor, wait, FIRST_COMPLETED

FIELDS = [
    "experiment", "arch", "circuit", "seed", "flat", "status",
    "wmin", "w_low_stress", "route_area_per_tile", "route_area_total",
    "crit_path_ns", "logic_area_total", "num_clb",
    "minw_seconds", "low_stress_seconds", "max_rss_mib", "arch_hash", "reused_from",
]

SPARSE_OPTIONS = ["--flat_routing", "on", "--max_router_iterations", "200"]

PATTERNS = {
    "wmin": r"Best routing used a channel width factor of (\d+)",
    "routed_w": r"Circuit successfully routed with a channel width factor of (\d+)",
    "route_area": r"Total routing area: ([\d.eE+-]+), per logic tile: ([\d.eE+-]+)",
    "crit_path": r"Final critical path delay \(least slack\): ([\d.eE+-]+) ns",
    "logic_area": r"Total used logic block area: ([\d.eE+-]+)",
    "num_clb": r"(\d+)\s+blocks of type: clb",
    "flow_time": r"The entire flow of VPR took ([\d.]+) seconds(?: \(max_rss ([\d.]+) MiB\))?",
}

running_processes = set()
process_lock = threading.Lock()
stop_requested = threading.Event()


# ----------------------------------------------------------------- helpers
def low_stress_width(wmin):
    """1.3 x Wmin rounded to the nearest even number (integer math, ties go up)."""
    return (13 * wmin + 10) // 20 * 2


def file_hash(path):
    with open(path, "rb") as f:
        return hashlib.sha1(f.read()).hexdigest()[:12]


def is_sparse(arch_path):
    with open(arch_path) as f:
        return "pin0_mux" in f.read()


def count_luts(blif_path):
    """Number of .names lines; used only to guess how long a circuit takes."""
    with open(blif_path) as f:
        return sum(1 for line in f if line.startswith(".names"))


def find(pattern, text, group=1, cast=float, first=False):
    """Value of a pattern in the VPR output: the last match, or the first if first=True."""
    matches = re.findall(pattern, text)
    if not matches:
        return None
    match = matches[0] if first else matches[-1]
    value = match[group - 1] if isinstance(match, tuple) else match
    return cast(value) if value != "" else None


def format_time(seconds):
    seconds = int(max(0, seconds))
    return f"{seconds // 3600:02d}:{seconds % 3600 // 60:02d}:{seconds % 60:02d}"


# ----------------------------------------------------------------- one VPR run
def run_vpr(cmd, run_dir, log_name):
    """Run VPR in run_dir, save its output to a gzipped log, return the output text."""
    start = time.time()
    with process_lock:
        if stop_requested.is_set():
            return "", 0.0
        # nice: UG machines are shared, so VPR runs at a lower priority.
        process = subprocess.Popen(["nice", "-n", "10"] + cmd, cwd=run_dir,
                                   stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                   universal_newlines=True)
        running_processes.add(process)
    output, _ = process.communicate()
    with process_lock:
        running_processes.discard(process)
    with gzip.open(os.path.join(run_dir, log_name + ".log.gz"), "wt") as f:
        f.write("# " + " ".join(cmd) + "\n" + output)
    return output, time.time() - start


def clean_run_dir(run_dir):
    """Delete the big VPR output files; keep only the gzipped logs."""
    for name in os.listdir(run_dir):
        if not name.endswith(".log.gz"):
            path = os.path.join(run_dir, name)
            if os.path.isdir(path):
                shutil.rmtree(path, ignore_errors=True)
            else:
                os.remove(path)


def error_tail(output, lines=3):
    """Last few non-empty lines of a VPR run, to show why it failed."""
    text = [l.strip() for l in output.splitlines() if l.strip()]
    return " | ".join(text[-lines:]) if text else "(VPR printed nothing)"


def run_job(job, vpr, work_root):
    row = {k: "" for k in FIELDS}
    row.update(experiment=job["experiment"], arch=job["arch"], circuit=job["circuit"],
               seed=job["seed"], flat=int(job["flat"]), arch_hash=job["hash"])
    run_dir = os.path.join(work_root, job["experiment"], job["arch"],
                           f"{job['circuit']}_seed{job['seed']}")
    shutil.rmtree(run_dir, ignore_errors=True)
    os.makedirs(run_dir)

    base = [vpr, job["arch_path"], job["blif_path"], "--seed", str(job["seed"])]
    if job["flat"]:
        base += SPARSE_OPTIONS

    # Step 1: minimum channel width.
    out, seconds = run_vpr(base, run_dir, "step1_min_width")
    row["minw_seconds"] = f"{seconds:.1f}"
    wmin = find(PATTERNS["wmin"], out, cast=int)
    if wmin is None:
        row["status"] = "stopped" if stop_requested.is_set() else "min_width_failed"
        clean_run_dir(run_dir)
        return row, error_tail(out)
    row["wmin"] = wmin

    # Step 2: low-stress routing at 1.3 x Wmin (even).
    width = low_stress_width(wmin)
    row["w_low_stress"] = width
    out, seconds = run_vpr(base + ["--route_chan_width", str(width)], run_dir,
                           "step2_low_stress")
    row["low_stress_seconds"] = f"{seconds:.1f}"
    routed = find(PATTERNS["routed_w"], out, cast=int)
    if routed != width:
        row["status"] = "stopped" if stop_requested.is_set() else "low_stress_failed"
        clean_run_dir(run_dir)
        return row, error_tail(out)

    row["route_area_total"] = find(PATTERNS["route_area"], out, 1)
    row["route_area_per_tile"] = find(PATTERNS["route_area"], out, 2)
    row["crit_path_ns"] = find(PATTERNS["crit_path"], out)
    row["logic_area_total"] = find(PATTERNS["logic_area"], out)
    # The first "blocks of type: clb" line is the netlist; the second is the whole device.
    row["num_clb"] = find(PATTERNS["num_clb"], out, cast=int, first=True)
    row["max_rss_mib"] = find(PATTERNS["flow_time"], out, 2)
    missing = [k for k in ("route_area_per_tile", "crit_path_ns", "logic_area_total", "num_clb")
               if row[k] is None]
    row["status"] = "ok" if not missing else "parse_failed:" + "+".join(missing)
    clean_run_dir(run_dir)
    return row, (error_tail(out) if missing else "")


# ----------------------------------------------------------------- progress bar
class Progress:
    """One line: bar, percent of estimated work, jobs, elapsed time, ETA."""

    def __init__(self, total_weight, total_jobs):
        self.total_weight = total_weight
        self.total_jobs = total_jobs
        self.done_weight = 0
        self.done_jobs = 0
        self.failed_jobs = 0
        self.start = time.time()
        self.tty = sys.stdout.isatty()
        self.last_plain_print = self.start

    def finish_job(self, weight, line, failed):
        self.done_weight += weight
        self.done_jobs += 1
        self.failed_jobs += int(failed)
        if self.tty:
            sys.stdout.write("\r\033[K")
        print(line, flush=True)
        self.draw(force=True)

    def draw(self, force=False):
        fraction = self.done_weight / self.total_weight if self.total_weight else 1.0
        elapsed = time.time() - self.start
        eta = elapsed * (1 - fraction) / fraction if fraction > 0 else 0
        width = 30
        filled = int(width * fraction)
        bar = "#" * filled + "." * (width - filled)
        text = (f"[{bar}] {100 * fraction:5.1f}% | jobs {self.done_jobs}/{self.total_jobs}"
                f" (failed {self.failed_jobs}) | elapsed {format_time(elapsed)}"
                f" | ETA {format_time(eta) if fraction > 0 else '--:--:--'}")
        if self.tty:
            sys.stdout.write("\r\033[K" + text)
            sys.stdout.flush()
        elif force or time.time() - self.last_plain_print > 600:
            # Output goes to a file: print the bar only when a job ends (or every 10 min).
            print(text, flush=True)
            self.last_plain_print = time.time()


# ----------------------------------------------------------------- main
def read_done(csv_path):
    done = {}
    if os.path.exists(csv_path):
        with open(csv_path) as f:
            for row in csv.DictReader(f):
                done[(row["experiment"], row["arch"], row["circuit"], row["seed"])] = row
    return done


def main():
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--vpr", required=True, help="path to the vpr executable")
    parser.add_argument("--bench", required=True, help="folder with the .blif circuits")
    parser.add_argument("--archs", nargs="+", required=True, help="architecture .xml files")
    parser.add_argument("--seeds", nargs="+", type=int, default=[1, 2, 3, 4, 5])
    parser.add_argument("--seeds-for", action="append", default=[], metavar="FOLDER=SEEDS",
                        help="other seeds for the files in one folder, e.g. part3=1,2 "
                             "(fewer seeds to screen many candidates)")
    parser.add_argument("--circuits", nargs="*", help="only these circuits (default: all)")
    parser.add_argument("--jobs", type=int, default=min(6, os.cpu_count() or 4),
                        help="VPR runs at the same time (default: 6, or fewer CPUs)")
    parser.add_argument("--csv", default="results/a4_results.csv", help="results file")
    parser.add_argument("--work", default=f"/tmp/{os.environ.get('USER', 'user')}/a4_runs",
                        help="scratch folder for VPR runs (keep it out of your home quota)")
    parser.add_argument("--retry-failed", action="store_true",
                        help="run again the jobs that failed before")
    args = parser.parse_args()

    vpr = os.path.abspath(os.path.expanduser(args.vpr))
    if not os.access(vpr, os.X_OK):
        sys.exit(f"Cannot run VPR at {vpr}")
    blifs = sorted(glob.glob(os.path.join(os.path.expanduser(args.bench), "*.blif")))
    if args.circuits:
        blifs = [b for b in blifs if os.path.basename(b)[:-5] in args.circuits]
    if not blifs:
        sys.exit("No .blif circuits found")
    lut_count = {b: count_luts(b) for b in blifs}

    seeds_for = {}
    for item in args.seeds_for:
        folder, _, seeds = item.partition("=")
        seeds_for[folder] = [int(x) for x in seeds.split(",") if x]

    os.makedirs(os.path.dirname(os.path.abspath(args.csv)), exist_ok=True)
    done = read_done(args.csv)
    done_by_hash = {(r["arch_hash"], r["circuit"], r["seed"]): r
                    for r in done.values() if r["status"] == "ok"}

    # Build the job list; the biggest circuits go first so the CPUs finish together.
    jobs, reused, planned = [], [], {}
    for arch_path in args.archs:
        arch_path = os.path.abspath(arch_path)
        experiment = os.path.basename(os.path.dirname(arch_path))
        arch = os.path.basename(arch_path)[:-4]
        arch_digest = file_hash(arch_path)
        flat = is_sparse(arch_path)
        for blif in blifs:
            circuit = os.path.basename(blif)[:-5]
            for seed in seeds_for.get(experiment, args.seeds):
                key = (experiment, arch, circuit, str(seed))
                old = done.get(key)
                if old and (old["status"] == "ok" or not args.retry_failed):
                    continue
                same = done_by_hash.get((arch_digest, circuit, str(seed)))
                if same:
                    row = dict(same, experiment=experiment, arch=arch,
                               reused_from=f"{same['experiment']}/{same['arch']}")
                    reused.append(row)
                    continue
                twin = planned.get((arch_digest, circuit, seed))
                if twin:
                    # Same file content as a job already in the list: run it once only.
                    twin["copies"].append((experiment, arch))
                    continue
                job = dict(experiment=experiment, arch=arch, arch_path=arch_path,
                           circuit=circuit, blif_path=blif, seed=seed, flat=flat,
                           hash=arch_digest, weight=lut_count[blif] * (3 if flat else 1),
                           copies=[])
                planned[(arch_digest, circuit, seed)] = job
                jobs.append(job)
    jobs.sort(key=lambda j: -j["weight"])

    new_file = not os.path.exists(args.csv)
    csv_file = open(args.csv, "a", newline="")
    writer = csv.DictWriter(csv_file, fieldnames=FIELDS)
    if new_file:
        writer.writeheader()
    for row in reused:
        writer.writerow(row)
    csv_file.flush()

    archs_listed = sorted({(j["experiment"], j["arch"], j["flat"]) for j in jobs})
    copies = sum(len(j["copies"]) for j in jobs)
    print(f"VPR:      {vpr}")
    print(f"Circuits: {len(blifs)}  Seeds: {args.seeds}  Parallel runs: {args.jobs}")
    for folder, seeds in seeds_for.items():
        print(f"  seeds for {folder}/: {seeds}")
    for experiment, arch, flat in archs_listed:
        print(f"  {experiment}/{arch}  ({'sparse: flat routing on' if flat else 'full crossbar'})")
    if reused or copies:
        print(f"Same architecture file seen twice: {len(reused) + copies} results are "
              f"copied instead of run again.")
    print(f"Jobs to run: {len(jobs)} (each job = 2 VPR runs). Results go to {args.csv}")
    if not jobs:
        return

    def handle_stop(signum, frame):
        stop_requested.set()
        with process_lock:
            for p in running_processes:
                p.terminate()
        print("\nStopping. Finished jobs are saved; run the same command to continue.",
              flush=True)

    signal.signal(signal.SIGINT, handle_stop)
    signal.signal(signal.SIGTERM, handle_stop)

    progress = Progress(sum(j["weight"] for j in jobs), len(jobs))
    progress.draw()
    instant_failures = 0  # failures in a row where a VPR step took under 5 seconds
    with ThreadPoolExecutor(max_workers=args.jobs) as pool:
        pending = {pool.submit(run_job, j, vpr, args.work): j for j in jobs}
        while pending:
            finished, _ = wait(list(pending), timeout=1.0, return_when=FIRST_COMPLETED)
            for future in finished:
                job = pending.pop(future)
                if future.cancelled():
                    continue
                row, error = future.result()
                if row["status"] == "stopped":
                    continue
                writer.writerow(row)
                for experiment, arch in job["copies"]:
                    writer.writerow(dict(row, experiment=experiment, arch=arch,
                                         reused_from=f"{job['experiment']}/{job['arch']}"))
                csv_file.flush()
                name = f"{job['experiment']}/{job['arch']} {job['circuit']} seed {job['seed']}"
                if row["status"] == "ok":
                    line = (f"done   {name}: Wmin {row['wmin']}, W {row['w_low_stress']}, "
                            f"area/tile {row['route_area_per_tile']:.0f}, "
                            f"delay {row['crit_path_ns']:.3f} ns")
                else:
                    line = f"FAILED {name}: {row['status']}\n       VPR said: {error}"
                progress.finish_job(job["weight"], line, row["status"] != "ok")
                step_seconds = row["low_stress_seconds"] or row["minw_seconds"]
                if row["status"] != "ok" and float(step_seconds or 0) < 5:
                    instant_failures += 1
                else:
                    instant_failures = 0
                if instant_failures >= 3 and not stop_requested.is_set():
                    print("\nSTOPPED: 3 jobs in a row failed within 5 seconds. VPR is not really "
                          "running, so this is a problem with the machine or the files, not with "
                          "the architectures. Read the 'VPR said' lines above, fix the cause, then "
                          "run the same command again with --retry-failed added.", flush=True)
                    handle_stop(None, None)
            if not finished:
                progress.draw()
            if stop_requested.is_set():
                for future in pending:
                    future.cancel()
    print()
    csv_file.close()
    print(f"Finished {progress.done_jobs} jobs ({progress.failed_jobs} failed) "
          f"in {format_time(time.time() - progress.start)}.")


if __name__ == "__main__":
    main()
