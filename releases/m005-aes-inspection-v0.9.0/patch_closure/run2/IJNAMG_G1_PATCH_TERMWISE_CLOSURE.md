# P01-IJNAMG-G1 termwise patch closure

- Run: `PROCESS2`
- Status: **FAIL**
- Process ID: `65640`
- Frozen case: `2 x 2` Q4, one `20 s` increment
- Committed-state mutations: `0`
- Matrix recomposition difference: `0.000e+00`

| Named lane | Scaled difference | Gate | Status |
|---|---:|---:|---|
| RU_EFFECTIVE_STRESS | 1.009e-15 | 1.0e-11 | PASS |
| RU_EQUIVALENT_PRESSURE | 9.791e-16 | 1.0e-11 | PASS |
| RP_STORAGE | 0.000e+00 | 1.0e-11 | PASS |
| RP_VOLUMETRIC_STRAIN | 0.000e+00 | 1.0e-11 | PASS |
| RP_WETTING_FLUX | 5.884e-18 | 1.0e-11 | PASS |
| RS_NONWETTING_STORAGE | 0.000e+00 | 1.0e-11 | PASS |
| RS_VOLUMETRIC_STRAIN | 0.000e+00 | 1.0e-11 | PASS |
| RS_PRESSURE_DRIVEN_FLUX | 5.828e-16 | 1.0e-11 | PASS |
| RS_CAPILLARY_GRADIENT_FLUX | 1.183e-19 | 1.0e-11 | PASS |

Pressure and saturation balances are reported separately. No total two-phase mass-balance claim is made.

A pass is bounded to this frozen manufactured patch and does not establish mesh/time convergence, Newton order, Q4 stability, engineering-scale validity, or production readiness.
