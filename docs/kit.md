# Run kit

Four Python 3 scripts, standard library only (matplotlib is optional, for one quick-look plot).

| Script | What it does |
|---|---|
| `make_archs.py` | writes the Part 1 and Part 2 architecture files from the two given files (`archs/part1`, `archs/part2a`, `archs/part2b`) |
| `make_part3.py` | writes the Part 3 candidates and `P0_baseline` into `archs/part3/` (list in `archs/part3/CANDIDATES.md`), including the `<fc_override>` (F) and custom `<switchblocklist>` (G) variants |
| `run_sweep.py` | runs VPR on every (architecture, circuit, seed): step 1 finds W_min, step 2 routes at 1.3 × W_min rounded to an even number; one CSV row per job |
| `summarize.py` | mean over seeds, then geometric mean over the circuits; prints a table and writes `summary.csv`, `per_circuit.csv`, `tables.tex` and `part1_quicklook.png` |

## Architecture files

| Folder | Files | Change from the given file |
|---|---|---|
| `given/` | the two given files | none (used to check VPR against the handout's frisc example) |
| `part1/` | `sparse_L1` … `sparse_L16` | sparse crossbar; wire length 1, 2, 4, 8, 16; the sb pattern has L+1 ones, the cb pattern L ones |
| `part2a/` | `full_L4_fc015/050/100` | full crossbar, length 4, clb Fc_in = Fc_out = 0.15 / 0.5 / 1.0 (io Fc stays 0.15) |
| `part2b/` | `sparse_L4_fc015/050/100` | the same with the sparse crossbar |
| `part3/` | `P0_baseline` + 31 candidates | Fc (A), wire R/C (B), mixed lengths (C), fewer switches on long wires (D), switch block type (E), combinations (R), Fc per wire type (F), custom switch blocks (G) |

`part1/sparse_L4.xml`, `part2b/sparse_L4_fc015.xml` and `part3/P0_baseline.xml` are the same file as the given sparse file, so `run_sweep.py` runs it once and copies the result (`reused_from` column).

## run_sweep.py

- Sparse-crossbar files (they contain `pin0_mux`) get `--flat_routing on --max_router_iterations 200`.
- Each job runs in its own folder under `--work` (default `/tmp/$USER/a4_runs`), so two VPR runs never write the same file. Large output files are deleted after each job; the two VPR logs are kept as `.log.gz`.
- VPR runs under `nice -n 10` because the lab machines are shared. `--jobs` (default 6) sets how many VPR runs go at once.
- `--seeds-for part3=1,2` gives the files of one folder other seeds (for example a quick 2-seed screen); seeds already done are skipped later.
- A failed job prints VPR's last lines. If 3 jobs in a row fail within 5 seconds, VPR is not really running (a machine or file problem), so the sweep stops by itself instead of marking every job failed. Fix the cause and run again with `--retry-failed`.
- Ctrl-C stops cleanly; the same command continues and skips finished jobs. `summarize.py` uses only the newest row of a job that was run again, so `results/a4_results.csv` also keeps the history of failed and repeated runs.
- If the low-stress run fails to route, the row is marked `low_stress_failed`, and `summarize.py` leaves that seed out and lists it.

## CSV columns

`wmin`, `w_low_stress`, `route_area_per_tile` (MWTA), `crit_path_ns`, `logic_area_total` and `num_clb` (logic block area per clb = total / num_clb), run times in seconds, VPR's peak memory, a hash of the architecture file, and `reused_from`.

## Checked

VPR built at commit `0e9f8c2` reproduces the handout's example (frisc, seed 2) exactly: full crossbar W_min 68, W 88, 5609.30 per tile, 9.68258 ns; sparse crossbar W_min 78, W 102, 8303.56 per tile, 9.59831 ns, 334 clbs, logic area 4.175e6.
