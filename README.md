# Mixed-Wire Routing: An FPGA Routing Architecture Study with VPR

![VTR / VPR](https://img.shields.io/badge/VTR%2FVPR-commit%200e9f8c2-1f6feb)
![Python](https://img.shields.io/badge/Python-standard%20library-3776ab)
![Architecture XML](https://img.shields.io/badge/arch%20files-45%20XML-555555)
![Jobs](https://img.shields.io/badge/place%20%26%20route%20jobs-1%2C640-555555)
![Result](https://img.shields.io/badge/area%E2%80%93delay%20product-%E2%88%924.2%25%20on%208%2F8%20circuits-2ea44f)

Programmable routing takes over half of an FPGA's area and critical-path delay, and every routing choice trades one against the other in a different way. With VPR, I ran 1,640 place-and-route jobs on 43 routing architectures and 8 circuits, varying wire length, pin connectivity, wire metal and switch patterns. Length-4 wires with Fc = 0.15 are best for one wire type, and mixing narrow length-2 and length-4 wires with 15% upper-metal wires cuts the area–delay product by another 4.2% on all 8 circuits, a gain that is significant alone but not after picking from 31 candidates.

![Area-delay trade-off of all candidates](docs/figures/part3_tradeoff.png)

*Fig. 1. Tile area and critical-path delay of all 31 new candidates vs. the baseline (cross). Dashed lines: equal area–delay product (ADP) change. Lower left is better; R2 is the best.*

## 1. Problem and research questions

The study uses a 40 nm-style VPR architecture with clusters of ten 6-input LUTs (k6, N10) and unidirectional, single-driver routing. The baseline is the given sparse-crossbar file: all wires of length 4, Fc_in = Fc_out = 0.15 and a Wilton switch block. Each architecture is judged on the whole tile: tile area (routing area per tile + logic block area) × critical-path delay.

| | Research question | Short answer |
|---|---|---|
| RQ1 | With one wire type, which wire length is best? | **Length 4**: lowest routing area, delay and ADP. L = 2 is 5.4% worse, L = 8 24%, L = 1 63% and L = 16 85%. |
| RQ2 | How many tracks should each logic block pin reach (Fc), and is a sparse crossbar worth it? | **Fc = 0.15** for both crossbars. The sparse crossbar has a **10% lower ADP** than the full crossbar (likely about 18% once a VPR area-counting effect is removed). |
| RQ3 | Can a mix of wire lengths and wire metals beat the best single wire type? | Yes: **50% narrow L2 + 35% narrow L4 + 15% upper-metal L4** (R2) lowers the ADP by **4.2%** [95% CI −6.6, −1.8] and is better on all 8 circuits. |
| RQ4 | Which wire option suits which length? | Short wires are limited by capacitance, so narrow wires win; long wires are limited by resistance, so upper-metal and wide wires win. An Elmore model puts the crossover at L ≈ 6, and VPR agrees. |
| RQ5 | How sure is the R2 result? | Significant as a single test (exact sign-flip p = 1/256, t-test p = 0.0024), but **not** after correcting for picking the best of 31 candidates. New benchmarks are needed to confirm it. |

## 2. Method

![Experiment flow](docs/figures/flow.png)

*Fig. 2. Flow used in all parts. Each job is one (architecture, circuit, seed) and runs VPR twice: run 1 finds the minimum channel width W_min, run 2 routes at W = 1.3 W_min (low stress) and gives the routing area per tile and the critical-path delay.*

| Item | Setting |
|---|---|
| Tool | VPR from VTR, commit `0e9f8c2` (checked against the handout's example: frisc, seed 2, both given files, exact match) |
| Benchmarks | 8 MCNC circuits (clma, elliptic, ex1010, frisc, pdc, s38417, s38584.1, spla), placement seeds 1–5 |
| Sparse crossbar options | `--flat_routing on --max_router_iterations 200` |
| Low-stress width | W = 1.3 × W_min, rounded to an even number (unidirectional wires come in pairs) |
| Tile area | routing area per tile + logic block (18,000 MWTA full crossbar, 12,500 sparse); MWTA = minimum-width transistor area |
| Averaging | arithmetic mean over the seeds of a circuit, then geometric mean over the 8 circuits |
| Failed runs | 6 of 1,640 jobs failed low-stress routing and were dropped; Part 3 compares only circuits and seeds both architectures have |

`make_archs.py` and `make_part3.py` write all 43 new architecture files from the 2 given ones, `run_sweep.py` runs the jobs in parallel (resumable, one CSV row per job), and `summarize.py` and `analysis/significance.py` build every table. Details are in [docs/kit.md](docs/kit.md).

## 3. Results

### RQ1: Wire length (Part 1)

![Part 1 results](docs/figures/part1.png)

*Fig. 3. Minimum channel width, routing area per tile, delay and ADP vs. wire length. Line: mean over 5 seeds and 8 circuits; light dots: each seed alone.*

| L | W_min | Routing area / tile (MWTA) | Delay (ns) | Tile area (MWTA) | ADP (10³ MWTA·ns) |
|---:|---:|---:|---:|---:|---:|
| 1 | 52.8 | 10,162 | 10.044 | 22,856 | 229.4 |
| 2 | 53.9 | 7,829 | 7.231 | 20,503 | 148.3 |
| **4** | 64.2 | **6,980** | **7.181** | **19,591** | **140.7** |
| 8 | 89.4 | 7,594 | 8.639 | 20,155 | 174.0 |
| 16 | 164.3 | 10,523 | 11.311 | 23,067 | 260.9 |

![Wire length schematic](docs/figures/wire_length.png)

*Fig. 4. (a) A 3-tile connection on wires of length 1, 4 and 8: the rest of a long wire is wasted. (b) With L = 4 only 1 in 4 tracks starts in a tile, so a signal has fewer wires to get on.*

W_min is flat up to L = 2 and then grows 3×, because long wires waste track and fewer of them start in each tile. Routing area is W × (area of one track per tile): the area per track falls with L (one driver every L tiles: 148, 111, 84, 65 and 49 MWTA), but beyond L = 4 W grows faster than that. Delay is U-shaped too: on short wires a connection passes many switches, and on long wires R and C both grow with L, so the wire delay grows about with L², and a short connection still pays for the whole wire.

### RQ2: Pin connectivity and crossbar (Part 2)

![Part 2 results](docs/figures/part2.png)

*Fig. 5. Part 2: all wires L = 4, Fc_in = Fc_out = Fc, full and sparse crossbar.*

| Crossbar | Fc | W_min | Routing area / tile | Delay (ns) | Tile area | ADP (10³) |
|---|---:|---:|---:|---:|---:|---:|
| Full | **0.15** | 54.6 | 4,672 | 6.875 | 22,758 | 156.5 |
| Full | 0.5 | 50.3 | 6,354 | 7.417 | 24,429 | 181.2 |
| Full | 1.0 | 49.6 | 8,322 | 8.181 | 26,409 | 216.1 |
| Sparse | **0.15** | 64.2 | 6,980 | 7.181 | 19,591 | **140.7** |
| Sparse | 0.5 | 49.6 | 7,709 | 7.738 | 20,276 | 156.9 |
| Sparse | 1.0 | 48.8 | 9,589 | 8.320 | 22,158 | 184.3 |

![Fc and crossbar schematic](docs/figures/fc_crossbar.png)

*Fig. 6. Left: one input pin with its 3 switches at Fc = 0.15 (black) and the extra ones at Fc = 1.0 (open). Right: inside the logic block, the full crossbar lets every pin reach every LUT input, the sparse one only input k of each LUT from group Ik.*

A higher Fc gives the router more ways on and off the routing, but most of the gain is from 0.15 to 0.5; from 0.15 to 1.0, W_min drops only 9% (full) and 24% (sparse) while the routing area grows 78% and 37%, and every extra switch loads the wires (+16–19% delay). The sparse crossbar needs 49% more routing area and 4.5% more delay at Fc = 0.15, but its logic block is 31% smaller, so its tile is 14% smaller and its ADP 10% lower. Flat routing makes VPR about 6× slower, and in a one-circuit test VPR reports about 30% more routing area at the same W with flat routing on; without this extra area the sparse crossbar's ADP would be roughly 18% below the full crossbar's.

### RQ4: Which wire option for which length

Each candidate in Part 3 may use narrow wires (2R, 0.6C), wide wires (0.4R, 1.2C), or upper-metal wires (0.25R, same C, at most 15% of the tracks). To choose before running VPR, I modelled one hop as a driver plus L tiles of wire with an Elmore delay:

```
T_hop(L) = R_drv C_out + L C_t (R_drv + R_w L / 2),    C_t = C_metal + C_load
```

with the given file's values (R_drv = 551 Ω, C_out = 4 fF, R_w = 101 Ω, C_metal = 22.5 fF per tile) and an estimated C_load = 5 fF of switch inputs per tile.

| L | Given wire | Narrow | Wide | Upper metal |
|---:|---:|---:|---:|---:|
| 1 | 18.7 ps | −24% | +9% | −6% |
| 2 | 38.1 ps | −21% | +5% | −11% |
| 4 | 85.0 ps | −14% | −2% | −20% |
| 8 | 212.3 ps | −4% | −13% | −31% |
| 16 | 600.2 ps | +7% | −25% | −44% |

For short wires R_drv ≫ R_w·L/2, so only C matters and narrow wires win; for long wires the R_w·C_t·L²/2 term dominates and low R wins. Narrow beats wide up to L* ≈ 6.1. VPR agrees: all-narrow L4 wires (B1) cut the ADP by 3.4%, all-wide (B2) by only 0.1%.

### RQ3: Search for a better architecture (Part 3)

![Search rounds](docs/figures/search_rounds.png)

*Fig. 7. 31 candidates in three rounds, all run with 5 seeds.*

| Group | Idea | Best result (ADP vs. baseline) |
|---|---|---|
| A | Fc_in and Fc_out apart (5 candidates) | −0.2%, within noise; a higher Fc_in cuts W_min 12–13% but adds delay |
| B | wire R and C at L4 | −3.4% (all narrow) |
| C | mixed lengths with long fast wires | −2.7% (50% L2 + 50% L4, narrow) |
| D | fewer switches on long wires | −2.2% |
| E | switch block type | universal +2.8%, subset +0.7%: Wilton stays |
| R | combinations of the best of round 1 | **−4.2% (R2)**; all six lower the ADP by 1.4–4.2% |
| F | Fc per wire type on R2 (`<fc_override>`) | −3.1%: more pins on the fast wires save tracks but slow them down |
| G | custom switch blocks on R2 (`<switchblocklist>`) | +7.4% to +13.9%: one input per new wire needs 13–19% more tracks |

![Ranking of all candidates](docs/figures/part3_ranking.png)

*Fig. 8. ADP change of each candidate vs. the baseline, with 95% confidence intervals over the 8 circuits.*

The best architecture, R2, keeps everything of the baseline and only replaces the single L4 wire type:

![R2 channel](docs/figures/r2_channel.png)

*Fig. 9. R2 channel, 20 tracks in one direction. Triangles are wire drivers; the grey band is the upper metal layer.*

| | W_min | Routing area / tile | Delay (ns) | Tile area | ADP (10³) |
|---|---:|---:|---:|---:|---:|
| Baseline (L4, Fc 0.15, Wilton) | 64.2 | 6,980 | 7.181 | 19,591 | 140.7 |
| R2 | 56.5 | 7,278 | 6.768 | 19,911 | 134.8 |
| Change | **−11.9%** | +4.3% | **−5.8%** | +1.6% | **−4.2%** |

Why it works: placement puts connected blocks close together, so most connections are short, and an L2 wire wastes less of its length; half of the L2 tracks start in each tile, so a signal has more places to get on (W_min −12%). For L2 and L4 the driver resistance dominates, so the 40% lower C of narrow wires makes each hop faster, at no area cost in VPR's model. The 15% upper-metal L4 wires have a quarter of the resistance, and the timing-driven router puts the most critical connections on them. The price is twice as many drivers on L2 wires, +4.3% routing area, but the logic block is 64% of the tile, so the tile grows only 1.6% while the delay drops 5.8%. The full file is [`archs/part3/R2_L2n50_L4n35_L4u15.xml`](archs/part3/R2_L2n50_L4n35_L4u15.xml); every candidate's numbers are in [docs/results.md](docs/results.md).

### RQ5: How sure is the gain?

![R2 per circuit](docs/figures/part3_per_circuit.png)

*Fig. 10. ADP change of R2 on each circuit (mean over 5 seeds). Red line: geometric mean; band: 95% confidence interval.*

With d_i = ln(ADP of R2 / ADP of baseline) on circuit i, the mean of the d_i is exactly the change of the geometric means, so the tests below test the reported −4.2%. All 8 d_i are negative, so in an exact sign-flip test (no normal assumption) the observed sum is the smallest of 2⁸ = 256 equally likely sums: p = 1/256 = 0.0039. A t-test gives t = −4.07, one-sided p = 0.0024, 95% interval [−6.6%, −1.8%].

But R2 was chosen after seeing 31 candidates on the same circuits. With a Bonferroni correction each test needs p ≤ 0.05/31 = 0.0016, which no candidate can reach with the exact test on 8 circuits (its smallest p is 1/256); with the t-test only R5 (p = 0.0012) and D3 (p = 0.0015) pass, and R2 just misses. Nor is R2 proved to be the single best: against B1 its gain is only −0.8% (p = 0.21), and with routing area alone B1 ranks first. `analysis/significance.py` reproduces every number of this section from `results/a4_results.csv`.

## 4. Limitations

- 8 circuits from one benchmark family, and Part 3 was designed and selected on the same circuits.
- VPR's area model counts only transistors, so narrow, wide and upper-metal wires change delay but not area, and metal congestion is not modelled.
- With flat routing VPR reports about 30% more routing area at the same W (one-circuit test); removing a rough estimate of this would shrink R2's gain to about −3.1%, behind B1 and R3.
- The upper-metal share is rounded to whole track pairs: 13.0–16.0% per run, 14.9% overall.
- C_load in the Elmore model is an estimate; above about 13 fF wide wires would catch up with narrow ones at L = 4.

## 5. Future work

- **Confirm R2 on new benchmarks** (for example the VTR or Titan suites), designed and tested on separate circuit sets.
- **Remove the flat-routing area effect** by measuring the extra routing area per track for every architecture, then re-rank the candidates.
- **Custom switch blocks with more inputs per wire.** G0–G2 failed because each new wire had only one input per direction; a pattern with Fs-like flexibility per wire type is still untested.
- **Metal-aware area.** Add wire width and spacing to the area model so wide and upper-metal wires are not free.
- **Search with a model.** Use the Elmore model and the 31 measured points to guide a wider search (segment mixes, Fc per wire type, switch points) before running VPR.

## 6. Reproduce

Needs VPR built from VTR commit `0e9f8c2` and the 8 MCNC `.blif` circuits (the course handout's `a4_benchmarks`, not included). Python 3 with the standard library only (matplotlib optional).

```
git clone https://github.com/verilog-to-routing/vtr-verilog-to-routing.git
cd vtr-verilog-to-routing && git checkout 0e9f8c2 && git submodule update --init && make -j8 vpr && cd ..
python3 run_sweep.py --vpr vtr-verilog-to-routing/vpr/vpr --bench a4_benchmarks --archs archs/given/*.xml --circuits frisc --seeds 2 --csv results/check.csv
python3 run_sweep.py --vpr vtr-verilog-to-routing/vpr/vpr --bench a4_benchmarks --archs archs/part1/*.xml archs/part2a/*.xml archs/part2b/*.xml archs/part3/*.xml --seeds 1 2 3 4 5 --jobs 6
python3 summarize.py --csv results/a4_results.csv --out results
python3 analysis/significance.py
```

The first run should print the handout's example (full crossbar: W_min 68, W 88, 5609 per tile, 9.683 ns; sparse: W_min 78, W 102, 8304 per tile, 9.598 ns). The full sweep took several hours with 6 parallel jobs on a shared lab machine. The last two commands need only `results/a4_results.csv`, which is included.

## Repository layout

```
make_archs.py           writes Part 1 and Part 2 architectures from the given files
make_part3.py           writes the 31 Part 3 candidates (list in archs/part3/CANDIDATES.md)
run_sweep.py            runs VPR on every (architecture, circuit, seed), in parallel, resumable
summarize.py            seed means, geometric means, tables, comparisons with the baseline
analysis/significance.py   paired tests of Part 3 (Section RQ5)
archs/                  given/, part1/, part2a/, part2b/, part3/ architecture XML files
results/                a4_results.csv (every job), summary.csv, per_circuit.csv
docs/                   kit notes, full Part 3 table, figures
```
