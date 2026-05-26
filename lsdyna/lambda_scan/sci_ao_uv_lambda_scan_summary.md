# SCI AO/UV Lambda Scan Summary

| Case | lambda | Status | Warnings | Failed solids | Deleted nodes | First failure time (ms) | Energy ratio |
|---|---:|---|---:|---:|---:|---:|---:|
| 00_pristine |  | normal | 0 | 0 | 0 |  | 0.99962 |
| 01_AO_only_updated |  | normal | 0 | 0 | 0 |  | 0.99977 |
| 02_UV_only_calibrated |  | normal | 0 | 0 | 0 |  | 0.99969 |
| 03_AO_UV_additive_lambda0 | 0.00 | normal | 0 | 0 | 0 |  | 0.99976 |
| 04_AO_UV_lambda2p5 | 2.50 | normal | 0 | 0 | 0 |  | 0.99976 |
| 05_AO_UV_lambda5p0 | 5.00 | normal | 0 | 0 | 0 |  | 0.99976 |
| 06_AO_UV_lambda10p0 | 10.00 | normal | 4 | 4 | 1 | 7.6188e-05 | 0.99980 |

## Interpretation

The additive AO+UV control (lambda = 0) produced 0 failed solid elements.
The strongest coupled case (lambda = 10) produced 4 failed solid elements with first failure at 7.6188e-05 ms.

This indicates that the present impact model has a coupling threshold: weak and moderate lambda values do not trigger element failure, while lambda = 10 produces visible impact damage.
