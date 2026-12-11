## Strict specificity (own - random swap) by derangement seed, Kimi K3.1 Pro

| Row | seed 0 | seed 1 | seed 2 | seed 3 | mean over seeds |
|---|---|---|---|---|---|
| claude__claude-sonnet-5 | 0.568 (n=100) | 0.626 (n=100) | 0.595 (n=100) | 0.604 (n=100) | 0.598 |
| comp_stride | 0.345 (n=100) | 0.375 (n=100) | 0.336 (n=100) | 0.352 (n=100) | 0.352 |
| checklist_inst | 0.329 (n=100) | 0.306 (n=100) | 0.296 (n=100) | 0.308 (n=100) | 0.310 |

### Paired margin of each model row over comp_stride and checklist_inst (mean [95% CI] over systems)

- claude__claude-sonnet-5 minus comp_stride: seed 0: +0.223 [+0.167,+0.279]; seed 1: +0.251 [+0.194,+0.309]; seed 2: +0.258 [+0.200,+0.318]; seed 3: +0.251 [+0.194,+0.307]
- claude__claude-sonnet-5 minus checklist_inst: seed 0: +0.239 [+0.164,+0.316]; seed 1: +0.320 [+0.250,+0.392]; seed 2: +0.299 [+0.227,+0.373]; seed 3: +0.295 [+0.227,+0.364]
