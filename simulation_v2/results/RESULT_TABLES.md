# Held-out simulation results

Synthetic WNTR experiments; adjacent-junction hits, not exact-pipe accuracy. Whole-scenario splits; no held-out pipe occurs in training or calibration.

| Method | Leak cases | Top-1 | Top-3 | Active event detected | Normal cases with flags | Normal flagged samples |
|---|---:|---:|---:|---:|---:|---:|
| baseline | 6 | 2/6 | 5/6 | 6/6 | 1/2 | 4/578 |
| gnn | 6 | 2/6 | 3/6 | 6/6 | 1/2 | 4/578 |

Scenario shortlist averages per-sample candidate scores over all sensor-flagged frames, without the true active window. No detection means no shortlist. Hit denominators include all six leak scenarios. Detection is the same shared sensor-pressure deficit gate for both methods, not an independent GNN detector.

| Method | Scenario | True pipe | True adjacent junctions | Predicted top-3 | Top-1 hit | Top-3 hit | Delay (min) | Outside-window flags |
|---|---|---|---|---|---|---|---:|---:|
| baseline | test_normal_0 | normal |  | none | False | False |  | 0 |
| baseline | test_normal_1 | normal |  | J12, J9, J2 | False | False |  | 4 |
| baseline | test_P7_0 | P7 | J2, J7 | J9, J7, J12 | False | True | 40.0 | 1 |
| baseline | test_P14_0 | P14 | J7, J10 | J9, J12, J7 | False | True | 0.0 | 1 |
| baseline | test_P18_0 | P18 | J12, J9 | J9, J12, J7 | True | True | 0.0 | 1 |
| baseline | test_P19_0 | P19 | J10, J13 | J9, J12, J7 | False | False | 0.0 | 2 |
| baseline | test_P21_0 | P21 | J12, J15 | J12, J9, J7 | True | True | 0.0 | 0 |
| baseline | test_P22_0 | P22 | J13, J14 | J9, J12, J14 | False | True | 0.0 | 0 |
| gnn | test_normal_0 | normal |  | none | False | False |  | 0 |
| gnn | test_normal_1 | normal |  | J1, J2, J6 | False | False |  | 4 |
| gnn | test_P7_0 | P7 | J2, J7 | J2, J1, J3 | True | True | 40.0 | 1 |
| gnn | test_P14_0 | P14 | J7, J10 | J15, J12, J14 | False | False | 0.0 | 1 |
| gnn | test_P18_0 | P18 | J12, J9 | J2, J1, J3 | False | False | 0.0 | 1 |
| gnn | test_P19_0 | P19 | J10, J13 | J2, J8, J3 | False | False | 0.0 | 2 |
| gnn | test_P21_0 | P21 | J12, J15 | J15, J12, J14 | True | True | 0.0 | 0 |
| gnn | test_P22_0 | P22 | J13, J14 | J15, J14, J12 | False | True | 0.0 | 0 |
