| id | change from the baseline (sparse crossbar, 100% L4, Fc 0.15, Wilton) |
|---|---|
| P0_baseline | none |
| A1_fc010_010 | Fc_in 0.10, Fc_out 0.10 |
| A2_fc015_010 | Fc_in 0.15, Fc_out 0.10 |
| A3_fc025_010 | Fc_in 0.25, Fc_out 0.10 |
| A4_fc025_015 | Fc_in 0.25, Fc_out 0.15 |
| A5_fc025_025 | Fc_in 0.25, Fc_out 0.25 |
| B1_L4narrow | all L4 narrow |
| B2_L4wide | all L4 wide |
| B3_L4narrow85_L4upper15 | 85% L4 narrow + 15% L4 upper metal |
| B4_L4base85_L4upper15 | 85% L4 + 15% L4 upper metal |
| C1_L4narrow85_L8upper15 | 85% L4 narrow + 15% L8 upper metal |
| C2_L4narrow85_L16upper15 | 85% L4 narrow + 15% L16 upper metal |
| C3_L4narrow70_L8wide15_L16upper15 | 70% L4 narrow + 15% L8 wide + 15% L16 upper metal |
| C4_L2narrow50_L4narrow50 | 50% L2 narrow + 50% L4 narrow |
| C5_L4narrow70_L8wide30 | 70% L4 narrow + 30% L8 wide |
| D1_C2_L16sb4 | as C2, L16 wires switch to other wires only every 4 tiles |
| D2_C2_L16sb4cb4 | as C2, L16 wires have switches and pin connections every 4 tiles |
| D3_C1_L8sb4cb4 | as C1, L8 wires have switches and pin connections every 4 tiles |
| E1_universal | universal switch block |
| E2_subset | subset (disjoint) switch block |
| R1_L2n45_L4n40_L8u15sb4cb4 | 45% L2 narrow + 40% L4 narrow + 15% L8 upper metal, L8 switches and pin connections every 4 tiles |
| R2_L2n50_L4n35_L4u15 | 50% L2 narrow + 35% L4 narrow + 15% L4 upper metal |
| R3_L2n35_L4n50_L8u15sb4cb4 | 35% L2 narrow + 50% L4 narrow + 15% L8 upper metal, L8 switches and pin connections every 4 tiles |
| R4_L2n60_L4n25_L8u15sb4cb4 | 60% L2 narrow + 25% L4 narrow + 15% L8 upper metal, L8 switches and pin connections every 4 tiles |
| R5_L2n45_L4n40_L8u15 | as R1, but the L8 wires have switches at every tile |
| R6_L2n45_L4n40_L8u15sb4 | as R1, but the L8 wires connect to pins at every tile |
| F1_R2_out_upper030 | as R2, logic block outputs reach 30% of the upper-metal wires (Fc_out 0.30 for L4u) |
| F2_R2_in_L2_010 | as R2, logic block inputs reach only 10% of the L2 wires (Fc_in 0.10 for L2n) |
| F3_R2_inout_upper030 | as R2, outputs and inputs reach 30% of the upper-metal wires (Fc 0.30 for L4u) |
| G0_R2_customSB | as R2, custom switch block: every wire type can drive every wire type |
| G1_R2_customSB_upper_from_L4 | as R2, custom switch block: upper-metal wires are driven only by L4 wires |
| G2_R2_customSB_upper_2x | as R2, custom switch block: upper-metal wires get 2 inputs per side |
