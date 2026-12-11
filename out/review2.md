## 1. Equal budget: model rows vs the union of baselines capped at 20 threats (100 systems, strict)

### Kimi K3.1 Pro: baselines judged on all 100 systems: fixed, checklist_inst, comp_stride, B1, B2 nn1, B2 nn2, B2 nn3, B3

- union of all 8 (mean 135 threats): own 0.782, swap 0.581, specificity +0.201
- union capped at 20: own 0.428, swap 0.197, specificity +0.231

| Row | own | specificity | Δspec vs capped union | Δspec vs full union | beyond capped union | beyond full union |
|---|---|---|---|---|---|---|
| Claude Sonnet 5 (n=100) | 0.734 | +0.568 | +0.337 [+0.270, +0.404] | +0.367 [+0.300, +0.435] | 0.377 | 0.103 |
| Claude Haiku 4.5 (n=100) | 0.701 | +0.522 | +0.291 [+0.225, +0.356] | +0.321 [+0.249, +0.390] | 0.337 | 0.094 |
| GPT-6.1 Sol (n=100) | 0.664 | +0.569 | +0.338 [+0.268, +0.410] | +0.368 [+0.292, +0.444] | 0.353 | 0.108 |
| Gemini 4 Neon (n=100) | 0.744 | +0.580 | +0.349 [+0.279, +0.422] | +0.379 [+0.312, +0.446] | 0.388 | 0.109 |
| Gemini 4 Carbon (n=100) | 0.721 | +0.569 | +0.338 [+0.272, +0.405] | +0.368 [+0.295, +0.441] | 0.368 | 0.119 |
| Gemini 4 Argon (n=100) | 0.725 | +0.584 | +0.353 [+0.283, +0.425] | +0.383 [+0.308, +0.458] | 0.386 | 0.122 |

### GPT-5.4 mini (direct): baselines judged on all 100 systems: fixed, checklist_inst, comp_stride

- union of all 3 (mean 58 threats): own 0.683, swap 0.575, specificity +0.108
- union capped at 20: own 0.485, swap 0.388, specificity +0.097

| Row | own | specificity | Δspec vs capped union | Δspec vs full union | beyond capped union | beyond full union |
|---|---|---|---|---|---|---|
| Claude Sonnet 5 (n=100) | 0.701 | +0.482 | +0.385 [+0.322, +0.447] | +0.373 [+0.305, +0.440] | 0.322 | 0.167 |
| Claude Haiku 4.5 (n=100) | 0.645 | +0.410 | +0.313 [+0.253, +0.373] | +0.302 [+0.236, +0.367] | 0.268 | 0.131 |
| GPT-6.1 Sol (n=100) | 0.632 | +0.473 | +0.377 [+0.306, +0.442] | +0.365 [+0.299, +0.428] | 0.305 | 0.152 |
| Gemini 4 Neon (n=100) | 0.707 | +0.506 | +0.409 [+0.348, +0.474] | +0.398 [+0.330, +0.470] | 0.314 | 0.155 |
| Gemini 4 Carbon (n=100) | 0.652 | +0.489 | +0.393 [+0.326, +0.457] | +0.381 [+0.301, +0.455] | 0.304 | 0.160 |
| Gemini 4 Argon (n=100) | 0.710 | +0.511 | +0.414 [+0.346, +0.483] | +0.403 [+0.334, +0.473] | 0.337 | 0.175 |

## 2. Mined baselines: swap partner inside vs outside the training folds (Kimi, strict, 100 systems)

Random partner in the same held-out fold (never seen in training) on 19 systems; in a training fold on 81.

| Row | specificity, partner held out | specificity, partner in training | difference [95% CI] |
|---|---|---|---|
| B1 | +0.298 | +0.275 | +0.023 [-0.083, +0.129] |
| B2 nn1 | +0.166 | +0.111 | +0.056 [-0.033, +0.144] |
| B2 nn2 | +0.197 | +0.213 | -0.016 [-0.135, +0.086] |
| B2 nn3 | +0.220 | +0.216 | +0.005 [-0.116, +0.111] |
| comp_stride | +0.259 | +0.365 | -0.107 [-0.221, +0.011] |
| B3 | +0.330 | +0.432 | -0.102 [-0.231, +0.034] |

Model margin over B1 on the held-out-partner systems only:

- Claude Sonnet 5: +0.274 [+0.126, +0.416] (n=19); all systems +0.289 [+0.219, +0.360]
- Claude Haiku 4.5: +0.225 [+0.062, +0.377] (n=19); all systems +0.243 [+0.171, +0.314]
- GPT-6.1 Sol: +0.255 [+0.132, +0.377] (n=19); all systems +0.290 [+0.225, +0.355]
- Gemini 4 Neon: +0.270 [+0.138, +0.395] (n=19); all systems +0.301 [+0.236, +0.367]
- Gemini 4 Carbon: +0.263 [+0.095, +0.423] (n=19); all systems +0.290 [+0.219, +0.360]
- Gemini 4 Argon: +0.307 [+0.171, +0.440] (n=19); all systems +0.305 [+0.232, +0.375]

## 3. Margin over each template with judge noise: joint bootstrap over systems and the two judges (strict)

| Row | template | Kimi only | GPT-5.4 mini only | joint (system and judge resampled) |
|---|---|---|---|---|
| Claude Sonnet 5 | checklist_inst | +0.239 [+0.164, +0.316] | +0.273 [+0.201, +0.346] | +0.256 [+0.182, +0.330] |
| Claude Sonnet 5 | comp_stride | +0.223 [+0.167, +0.279] | +0.182 [+0.124, +0.240] | +0.203 [+0.144, +0.259] |
| Claude Haiku 4.5 | checklist_inst | +0.192 [+0.109, +0.275] | +0.202 [+0.131, +0.271] | +0.197 [+0.120, +0.273] |
| Claude Haiku 4.5 | comp_stride | +0.176 [+0.115, +0.238] | +0.110 [+0.053, +0.169] | +0.143 [+0.083, +0.205] |
| GPT-6.1 Sol | checklist_inst | +0.240 [+0.172, +0.306] | +0.265 [+0.190, +0.336] | +0.252 [+0.185, +0.323] |
| GPT-6.1 Sol | comp_stride | +0.224 [+0.167, +0.279] | +0.174 [+0.111, +0.234] | +0.199 [+0.137, +0.257] |
| Gemini 4 Neon | checklist_inst | +0.251 [+0.182, +0.327] | +0.298 [+0.231, +0.372] | +0.274 [+0.206, +0.345] |
| Gemini 4 Neon | comp_stride | +0.235 [+0.177, +0.292] | +0.206 [+0.146, +0.270] | +0.221 [+0.162, +0.280] |
| Gemini 4 Carbon | checklist_inst | +0.239 [+0.165, +0.314] | +0.281 [+0.205, +0.357] | +0.260 [+0.186, +0.334] |
| Gemini 4 Carbon | comp_stride | +0.224 [+0.161, +0.285] | +0.190 [+0.125, +0.254] | +0.207 [+0.144, +0.269] |
| Gemini 4 Argon | checklist_inst | +0.255 [+0.181, +0.332] | +0.303 [+0.233, +0.375] | +0.279 [+0.206, +0.353] |
| Gemini 4 Argon | comp_stride | +0.239 [+0.183, +0.296] | +0.211 [+0.145, +0.277] | +0.225 [+0.162, +0.288] |

Joint CIs above zero: 12 of 12.

## 4. Judge over-credit on human-labelled pairs, by source and own vs swap (strict, adjudicated labels)

Cells: pairs the judge credits / pairs humans reject (over-credit), and pairs the judge rejects / pairs humans accept (under-credit).

| Judge | source | own: over | swap: over | own: under | swap: under |
|---|---|---|---|---|---|
| primary GPT-5.4 mini | model | 7/25 | 14/43 | 1/13 | 1/11 |
| primary GPT-5.4 mini | template | 0/0 | 0/0 | 0/0 | 0/0 |
| Kimi K3.1 Pro | model | 4/18 | 5/31 | 1/9 | 2/8 |
| Kimi K3.1 Pro | template | 3/10 | 0/10 | 0/3 | 2/5 |
| direct-API GPT-5.4 mini | model | 2/12 | 6/21 | 1/8 | 1/4 |
| direct-API GPT-5.4 mini | template | 6/10 | 1/10 | 0/3 | 2/5 |

## 5. CNCF: project- and threat-weighted specificity gaps, sign-flip permutation, Holm (strict, 10 projects)

### Kimi K3.1 Pro: 14 model rows x 4 baselines = 56 tests (smallest attainable exact p with 10 projects: 0.0020)

| Baseline | gaps, project-weighted | gaps, threat-weighted | p < 0.05 unadjusted | Holm within baseline | Holm over all |
|---|---|---|---|---|---|
| CN checklist | +0.58 to +0.72 | +0.53 to +0.69 | 14/14 | 0/14 | 0/14 |
| CN inst | +0.09 to +0.23 | +0.14 to +0.31 | 1/14 | 0/14 | 0/14 |
| CN stride | +0.39 to +0.53 | +0.39 to +0.55 | 14/14 | 14/14 | 0/14 |
| AWS checklist | +0.58 to +0.72 | +0.53 to +0.69 | 14/14 | 14/14 | 0/14 |

### GPT-5.4 mini (direct): 14 model rows x 4 baselines = 56 tests (smallest attainable exact p with 10 projects: 0.0020)

| Baseline | gaps, project-weighted | gaps, threat-weighted | p < 0.05 unadjusted | Holm within baseline | Holm over all |
|---|---|---|---|---|---|
| CN checklist | +0.42 to +0.61 | +0.31 to +0.66 | 14/14 | 5/14 | 0/14 |
| CN inst | +0.07 to +0.26 | -0.09 to +0.26 | 8/14 | 0/14 | 0/14 |
| CN stride | +0.23 to +0.42 | +0.18 to +0.54 | 14/14 | 14/14 | 0/14 |
| AWS checklist | +0.42 to +0.61 | +0.31 to +0.66 | 13/14 | 1/14 | 0/14 |

