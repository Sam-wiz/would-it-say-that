## Second judge (Kimi K3.1 Pro), strict_v2 (pytm judged on 100 of 100 systems)

| Row | n | own | swap | specificity | share |
|---|---|---|---|---|---|
| pytm | 100 | 0.06 | 0.01 | +0.06 | 0.92 |
| fixed | 100 | 0.51 | 0.52 | -0.01 | -0.01 |
| checklist_inst | 100 | 0.48 | 0.15 | +0.33 | 0.68 |
| comp_stride | 100 | 0.43 | 0.09 | +0.35 | 0.80 |
| B1 library | 100 | 0.39 | 0.11 | +0.28 | 0.72 |
| B2 nn1 | 100 | 0.18 | 0.05 | +0.12 | 0.69 |
| B2 nn2 | 100 | 0.30 | 0.09 | +0.21 | 0.70 |
| B2 nn3 | 100 | 0.37 | 0.15 | +0.22 | 0.59 |
| B3 service library | 100 | 0.49 | 0.08 | +0.41 | 0.84 |
| claude__claude-sonnet-5 | 100 | 0.73 | 0.17 | +0.57 | 0.77 |
| claude__claude-haiku-4-5-20251001 | 100 | 0.70 | 0.18 | +0.52 | 0.74 |
| codex__gpt-6.1-sol | 100 | 0.66 | 0.09 | +0.57 | 0.86 |
| agy__gemini-4-neon-high | 100 | 0.74 | 0.16 | +0.58 | 0.78 |
| agy__gemini-4-carbon-high | 100 | 0.72 | 0.15 | +0.57 | 0.79 |
| agy__gemini-4-argon-high | 100 | 0.73 | 0.14 | +0.58 | 0.81 |

### Paired specificity, mean [95% CI] over systems

- pytm minus fixed: +0.06 [-0.02,+0.14] (n=100)
- pytm minus checklist_inst: -0.27 [-0.34,-0.21] (n=100)
- pytm minus comp_stride: -0.29 [-0.34,-0.24] (n=100)
- pytm minus B3 service library: -0.36 [-0.41,-0.30] (n=100)
- claude__claude-sonnet-5 minus pytm: specificity +0.51 [+0.45,+0.57]; own +0.67 [+0.63,+0.72]
- claude__claude-haiku-4-5-20251001 minus pytm: specificity +0.47 [+0.40,+0.53]; own +0.64 [+0.60,+0.68]
- codex__gpt-6.1-sol minus pytm: specificity +0.51 [+0.45,+0.57]; own +0.60 [+0.55,+0.65]
- agy__gemini-4-neon-high minus pytm: specificity +0.52 [+0.47,+0.58]; own +0.68 [+0.64,+0.73]
- agy__gemini-4-carbon-high minus pytm: specificity +0.51 [+0.45,+0.57]; own +0.66 [+0.61,+0.71]
- agy__gemini-4-argon-high minus pytm: specificity +0.53 [+0.47,+0.59]; own +0.66 [+0.62,+0.71]

### pytm and the baseline union (fixed, checklist_inst, comp_stride, B1 library, B2 nn1, B2 nn2, B2 nn3, B3 service library)

- n=100: union without pytm 0.782; with pytm 0.788; pytm alone adds 0.006
- claude__claude-sonnet-5: beyond 0.103 -> 0.097 with pytm (n=100)
- claude__claude-haiku-4-5-20251001: beyond 0.094 -> 0.088 with pytm (n=100)
- codex__gpt-6.1-sol: beyond 0.108 -> 0.104 with pytm (n=100)
- agy__gemini-4-neon-high: beyond 0.109 -> 0.103 with pytm (n=100)
- agy__gemini-4-carbon-high: beyond 0.119 -> 0.113 with pytm (n=100)
- agy__gemini-4-argon-high: beyond 0.122 -> 0.116 with pytm (n=100)

## GPT-5.4 mini, direct API, strict_v2 (pytm judged on 100 of 100 systems)

| Row | n | own | swap | specificity | share |
|---|---|---|---|---|---|
| pytm | 100 | 0.06 | 0.01 | +0.05 | 0.80 |
| fixed | 100 | 0.55 | 0.55 | +0.00 | 0.00 |
| checklist_inst | 100 | 0.45 | 0.24 | +0.21 | 0.46 |
| comp_stride | 100 | 0.45 | 0.15 | +0.30 | 0.66 |
| claude__claude-sonnet-5 | 100 | 0.70 | 0.22 | +0.48 | 0.69 |
| claude__claude-haiku-4-5-20251001 | 100 | 0.65 | 0.24 | +0.41 | 0.64 |
| codex__gpt-6.1-sol | 100 | 0.63 | 0.16 | +0.47 | 0.75 |
| agy__gemini-4-neon-high | 100 | 0.71 | 0.20 | +0.51 | 0.72 |
| agy__gemini-4-carbon-high | 100 | 0.65 | 0.16 | +0.49 | 0.75 |
| agy__gemini-4-argon-high | 100 | 0.71 | 0.20 | +0.51 | 0.72 |

### Paired specificity, mean [95% CI] over systems

- pytm minus fixed: +0.05 [-0.01,+0.11] (n=100)
- pytm minus checklist_inst: -0.16 [-0.23,-0.09] (n=100)
- pytm minus comp_stride: -0.25 [-0.31,-0.19] (n=100)
- claude__claude-sonnet-5 minus pytm: specificity +0.43 [+0.37,+0.49]; own +0.64 [+0.59,+0.69]
- claude__claude-haiku-4-5-20251001 minus pytm: specificity +0.36 [+0.30,+0.42]; own +0.59 [+0.54,+0.63]
- codex__gpt-6.1-sol minus pytm: specificity +0.43 [+0.36,+0.49]; own +0.57 [+0.52,+0.62]
- agy__gemini-4-neon-high minus pytm: specificity +0.46 [+0.40,+0.52]; own +0.65 [+0.60,+0.69]
- agy__gemini-4-carbon-high minus pytm: specificity +0.44 [+0.37,+0.51]; own +0.59 [+0.53,+0.65]
- agy__gemini-4-argon-high minus pytm: specificity +0.46 [+0.40,+0.52]; own +0.65 [+0.60,+0.69]

### pytm and the baseline union (fixed, checklist_inst, comp_stride)

- n=100: union without pytm 0.683; with pytm 0.691; pytm alone adds 0.008
- claude__claude-sonnet-5: beyond 0.167 -> 0.162 with pytm (n=100)
- claude__claude-haiku-4-5-20251001: beyond 0.131 -> 0.125 with pytm (n=100)
- codex__gpt-6.1-sol: beyond 0.152 -> 0.147 with pytm (n=100)
- agy__gemini-4-neon-high: beyond 0.155 -> 0.147 with pytm (n=100)
- agy__gemini-4-carbon-high: beyond 0.160 -> 0.154 with pytm (n=100)
- agy__gemini-4-argon-high: beyond 0.175 -> 0.167 with pytm (n=100)

