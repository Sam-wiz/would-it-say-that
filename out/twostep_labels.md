# Two-step judge vs adjudicated strict labels (120 pairs)

| Judge | All | Model pairs | Template pairs | over-credit model / template | under-credit model / template |
|---|---|---|---|---|---|
| Kimi K3.1 Pro, one call (strict_v2) | 0.57 [0.39, 0.74] n=94 | 0.57 [0.33, 0.77] n=66 | 0.58 [0.20, 0.89] n=28 | 9/49 / 3/20 | 3/17 / 2/8 |
| Kimi K3.1 Pro, two calls (twostep) | 0.48 [0.34, 0.63] n=120 | 0.46 [0.30, 0.62] n=92 | 0.54 [0.21, 0.84] n=28 | 24/68 / 5/20 | 1/24 / 1/8 |
| Kimi K3.1 Pro, step 1 only (target) | 0.37 [0.25, 0.51] n=120 | 0.36 [0.23, 0.49] n=92 | 0.43 [0.12, 0.72] n=28 | 33/68 / 7/20 | 0/24 / 1/8 |
| Kimi K3.1 Pro, one call (strict_v2), common pairs | 0.57 [0.39, 0.74] n=94 | 0.57 [0.33, 0.77] n=66 | 0.58 [0.20, 0.89] n=28 | 9/49 / 3/20 | 3/17 / 2/8 |
| Kimi K3.1 Pro, two calls (twostep), common pairs | 0.51 [0.35, 0.67] n=94 | 0.50 [0.30, 0.69] n=66 | 0.54 [0.21, 0.84] n=28 | 15/49 / 5/20 | 1/17 / 1/8 |
| Kimi K3.1 Pro, step 1 only (target), common pairs | 0.40 [0.26, 0.55] n=94 | 0.39 [0.23, 0.56] n=66 | 0.43 [0.12, 0.72] n=28 | 22/49 / 7/20 | 0/17 / 1/8 |
