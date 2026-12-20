# Part 3: all candidates

Every candidate against the baseline (sparse crossbar, all L4 wires, Fc = 0.15, Wilton switch block), % change on the same circuits and seeds (8 circuits, 5 seeds each). Lower is better. Made by `python3 analysis/significance.py`; the same numbers are in the report's Table 6.

Wire options: narrow = 2R, 0.6C; wide = 0.4R, 1.2C; upper metal = 0.25R, same C (at most 15% of the tracks). Lx = wire of length x.

| ID | Change from the baseline | W_min | Tile area | Delay | ADP [95% CI] | one-sided p (t-test) | ADP, routing area only |
|---|---|---:|---:|---:|---|---:|---:|
| A1 | Fc_in 0.10, Fc_out 0.10 | +15.0 | +1.3 | +0.1 | +1.4 [+0.1, +2.6] | 0.0170 | +3.6 |
| A2 | Fc_in 0.15, Fc_out 0.10 | +1.0 | -0.9 | +0.7 | -0.2 [-1.3, +1.0] | 0.3784 | -1.6 |
| A3 | Fc_in 0.25, Fc_out 0.10 | -11.8 | -1.7 | +3.9 | +2.2 [+0.3, +4.1] | 0.0138 | -0.6 |
| A4 | Fc_in 0.25, Fc_out 0.15 | -12.3 | -0.8 | +2.9 | +2.2 [+0.1, +4.2] | 0.0199 | +1.0 |
| A5 | Fc_in 0.25, Fc_out 0.25 | -13.4 | +1.1 | +1.6 | +2.7 [+1.2, +4.2] | 0.0016 | +5.0 |
| B1 | all L4 narrow | -0.5 | -0.1 | -3.3 | -3.4 [-5.7, -1.0] | 0.0060 | -3.7 |
| B2 | all L4 wide | +0.7 | +0.2 | -0.3 | -0.1 [-1.7, +1.6] | 0.4549 | +0.3 |
| B3 | 85% L4 narrow + 15% L4 upper metal | +0.7 | +0.4 | -3.6 | -3.2 [-5.1, -1.3] | 0.0028 | -2.6 |
| B4 | 85% L4 + 15% L4 upper metal | +0.0 | +0.2 | -0.4 | -0.2 [-2.0, +1.7] | 0.4200 | +0.3 |
| C1 | 85% L4 narrow + 15% L8 upper metal | +3.5 | +0.3 | -1.6 | -1.3 [-2.9, +0.4] | 0.0556 | -0.8 |
| C2 | 85% L4 narrow + 15% L16 upper metal | +6.5 | +0.5 | +0.8 | +1.3 [-0.3, +3.0] | 0.0462 | +2.2 |
| C3 | 70% L4 narrow + 15% L8 wide + 15% L16 upper metal | +9.1 | +0.1 | +2.3 | +2.4 [+0.9, +4.1] | 0.0039 | +2.9 |
| C4 | 50% L2 narrow + 50% L4 narrow | -11.9 | +1.5 | -4.1 | -2.7 [-5.0, -0.3] | 0.0156 | -0.5 |
| C5 | 70% L4 narrow + 30% L8 wide | +5.6 | -0.1 | -1.4 | -1.5 [-3.4, +0.5] | 0.0583 | -1.6 |
| D1 | as C2, L16 wires switch to other wires only every 4 tiles | +6.8 | -0.5 | +1.6 | +1.0 [-1.6, +3.7] | 0.2008 | +0.3 |
| D2 | as C2, L16 wires have switches and pin connections every 4 tiles | +11.5 | +0.2 | -0.2 | +0.1 [-1.4, +1.6] | 0.4568 | +0.6 |
| D3 | as C1, L8 wires have switches and pin connections every 4 tiles | +9.6 | +0.5 | -2.7 | -2.2 [-3.4, -1.0] | 0.0015 | -1.3 |
| E1 | universal switch block | +3.0 | +1.1 | +1.8 | +2.8 [+0.7, +5.0] | 0.0076 | +4.5 |
| E2 | subset (disjoint) switch block | -1.3 | +0.7 | -0.0 | +0.7 [-0.0, +1.4] | 0.0297 | +1.9 |
| F1 | as R2, logic block outputs reach 30% of the upper-metal wires (Fc_out 0.30 for L4u) | -12.4 | +1.6 | -4.6 | -3.1 [-5.7, -0.3] | 0.0168 | -0.5 |
| F2 | as R2, logic block inputs reach only 10% of the L2 wires (Fc_in 0.10 for L2n) | -6.7 | +2.9 | -5.1 | -2.3 [-5.5, +1.0] | 0.0709 | +2.3 |
| F3 | as R2, outputs and inputs reach 30% of the upper-metal wires (Fc 0.30 for L4u) | -15.1 | +1.4 | -4.3 | -2.9 [-4.7, -1.1] | 0.0039 | -0.8 |
| G0 | as R2, custom switch block: every wire type can drive every wire type | +17.0 | +5.1 | +8.4 | +13.9 [+5.5, +22.9] | 0.0026 | +23.5 |
| G1 | as R2, custom switch block: upper-metal wires are driven only by L4 wires | +18.8 | +5.8 | +6.6 | +12.7 [+3.2, +23.0] | 0.0074 | +23.1 |
| G2 | as R2, custom switch block: upper-metal wires get 2 inputs per side | +13.3 | +4.8 | +2.5 | +7.4 [+0.3, +15.0] | 0.0219 | +15.8 |
| R1 | 45% L2 narrow + 40% L4 narrow + 15% L8 upper metal, L8 switches and pin connections every 4 tiles | -4.3 | +1.3 | -4.0 | -2.8 [-5.7, +0.2] | 0.0331 | -0.7 |
| R2 | 50% L2 narrow + 35% L4 narrow + 15% L4 upper metal | -11.9 | +1.6 | -5.8 | **-4.2** [-6.6, -1.8] | 0.0024 | -1.7 |
| R3 | 35% L2 narrow + 50% L4 narrow + 15% L8 upper metal, L8 switches and pin connections every 4 tiles | -3.4 | +0.8 | -4.3 | -3.6 [-6.0, -1.1] | 0.0053 | -2.5 |
| R4 | 60% L2 narrow + 25% L4 narrow + 15% L8 upper metal, L8 switches and pin connections every 4 tiles | -6.6 | +2.1 | -3.5 | -1.4 [-5.5, +2.8] | 0.2241 | +1.8 |
| R5 | as R1, but the L8 wires have switches at every tile | -9.1 | +1.2 | -4.6 | -3.5 [-5.2, -1.7] | 0.0012 | -1.5 |
| R6 | as R1, but the L8 wires connect to pins at every tile | -8.0 | +0.8 | -4.5 | -3.8 [-6.2, -1.2] | 0.0050 | -2.5 |

The p column tests the change in the direction it went. Over 31 candidates a 5% family-wise error needs p ≤ 0.0016 (Bonferroni): among the gains, only R5 and D3 reach it with the t-test. The last column uses the routing area alone instead of the whole tile; with that definition B1 ranks first.

## Round 3 features

F3 gives the logic block pins Fc = 0.30 to the upper-metal wires and 0.15 to the others:

```xml
<fc in_type="frac" in_val="0.15" out_type="frac" out_val="0.15">
  <fc_override port_name="O"  segment_name="L4_upper_2" fc_type="frac" fc_val="0.3"/>
  <fc_override port_name="I0" segment_name="L4_upper_2" fc_type="frac" fc_val="0.3"/>
  <!-- ... the same for I1 to I5 -->
</fc>
```

G0 replaces the Wilton block with a custom `<switchblocklist>`: each `<wireconn>` gives every new wire of one type one input, picked from the wires of all types that arrive from that side (files `archs/part3/G*.xml`, written by `make_part3.py`).
