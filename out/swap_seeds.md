## Strict specificity (own - random swap) by derangement seed, Kimi K3.1 Pro

| Row | seed 0 | seed 1 | seed 2 | seed 3 | mean over seeds |
|---|---|---|---|---|---|
| claude__claude-sonnet-5 | 0.568 (n=100) | 0.626 (n=100) | 0.595 (n=100) | 0.604 (n=100) | 0.598 |
| comp_stride | 0.348 (n=99) | 0.377 (n=99) | 0.344 (n=99) | 0.356 (n=99) | 0.356 |
| checklist_inst | 0.329 (n=100) | 0.306 (n=100) | 0.296 (n=100) | 0.308 (n=100) | 0.310 |

### Paired margin of each model row over comp_stride and checklist_inst (mean [95% CI] over systems)

- claude__claude-sonnet-5 minus comp_stride: seed 0: +0.222 [+0.165,+0.280]; seed 1: +0.252 [+0.195,+0.312]; seed 2: +0.256 [+0.196,+0.318]; seed 3: +0.247 [+0.188,+0.303]
- claude__claude-sonnet-5 minus checklist_inst: seed 0: +0.239 [+0.164,+0.316]; seed 1: +0.320 [+0.250,+0.392]; seed 2: +0.299 [+0.227,+0.373]; seed 3: +0.295 [+0.227,+0.364]
