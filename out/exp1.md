## nvidia__moonshotai__kimi-k3.1-pro__nothink strict_v2

| Row | n | own | swap rand | swap near | spec | share | spec@k |
|---|---|---|---|---|---|---|---|
| claude__claude-sonnet-5 | 100 | 0.73 | 0.17 | 0.30 | 0.57 | 0.77 | 0.32 |
| claude__claude-haiku-4-5-20251001 | 100 | 0.70 | 0.18 | 0.30 | 0.52 | 0.74 | 0.25 |
| codex__gpt-6.1-sol | 100 | 0.66 | 0.09 | 0.23 | 0.57 | 0.86 | 0.31 |
| agy__gemini-4-neon-high | 100 | 0.74 | 0.16 | 0.32 | 0.58 | 0.78 | 0.35 |
| agy__gemini-4-carbon-high | 100 | 0.72 | 0.15 | 0.31 | 0.57 | 0.79 | 0.37 |
| agy__gemini-4-argon-high | 100 | 0.73 | 0.14 | 0.31 | 0.58 | 0.81 | 0.35 |
| fixed | 100 | 0.51 | 0.52 | 0.55 | -0.01 | -0.01 | -0.00 |
| checklist_inst | 100 | 0.48 | 0.15 | 0.29 | 0.33 | 0.68 | 0.16 |
| comp_stride | 100 | 0.43 | 0.09 | 0.18 | 0.35 | 0.80 | 0.17 |
| B1 library | 100 | 0.39 | 0.11 | 0.19 | 0.28 | 0.72 | 0.13 |
| B2 nn1 | 100 | 0.18 | 0.05 | 0.65 | 0.12 | 0.69 | 0.10 |
| B2 nn2 | 100 | 0.30 | 0.09 | 0.68 | 0.21 | 0.70 | 0.11 |
| B2 nn3 | 100 | 0.37 | 0.15 | 0.70 | 0.22 | 0.59 | 0.09 |

### Paired own-coverage gap, model minus baseline (decision rule: baseline within 0.05 = headline)

- B1 library: +0.35 [+0.30,+0.40]; +0.31 [+0.26,+0.36]; +0.28 [+0.22,+0.33]; +0.36 [+0.31,+0.41]; +0.33 [+0.28,+0.39]; +0.34 [+0.29,+0.39]
  specificity gap: +0.29 [+0.22,+0.36]; +0.24 [+0.17,+0.31]; +0.29 [+0.23,+0.35]; +0.30 [+0.24,+0.37]; +0.29 [+0.22,+0.36]; +0.31 [+0.23,+0.37]
- B2 nn1: +0.56 [+0.52,+0.60]; +0.53 [+0.48,+0.57]; +0.49 [+0.43,+0.54]; +0.57 [+0.52,+0.62]; +0.55 [+0.50,+0.59]; +0.55 [+0.50,+0.60]
  specificity gap: +0.45 [+0.38,+0.51]; +0.40 [+0.33,+0.47]; +0.45 [+0.38,+0.52]; +0.46 [+0.39,+0.52]; +0.45 [+0.38,+0.51]; +0.46 [+0.39,+0.53]
- B2 nn2: +0.43 [+0.39,+0.48]; +0.40 [+0.35,+0.45]; +0.36 [+0.31,+0.41]; +0.44 [+0.40,+0.49]; +0.42 [+0.37,+0.47]; +0.42 [+0.37,+0.47]
  specificity gap: +0.36 [+0.28,+0.43]; +0.31 [+0.24,+0.39]; +0.36 [+0.29,+0.43]; +0.37 [+0.30,+0.44]; +0.36 [+0.29,+0.43]; +0.37 [+0.30,+0.45]
- B2 nn3: +0.37 [+0.31,+0.42]; +0.33 [+0.28,+0.39]; +0.30 [+0.24,+0.35]; +0.38 [+0.32,+0.42]; +0.35 [+0.30,+0.41]; +0.36 [+0.30,+0.41]
  specificity gap: +0.35 [+0.28,+0.42]; +0.31 [+0.23,+0.38]; +0.35 [+0.28,+0.43]; +0.36 [+0.29,+0.43]; +0.35 [+0.28,+0.42]; +0.37 [+0.30,+0.44]
- comp_stride: +0.30 [+0.25,+0.35]; +0.27 [+0.22,+0.31]; +0.23 [+0.18,+0.28]; +0.31 [+0.26,+0.36]; +0.29 [+0.23,+0.34]; +0.29 [+0.24,+0.34]
  specificity gap: +0.22 [+0.17,+0.28]; +0.18 [+0.11,+0.24]; +0.22 [+0.17,+0.28]; +0.24 [+0.18,+0.29]; +0.22 [+0.16,+0.28]; +0.24 [+0.18,+0.30]

### Own coverage by max Jaccard to the training fold (near-duplicates act like partial leakage)

| Row | J 0.00-0.30 (n=22) | J 0.30-0.45 (n=36) | J 0.45-1.00 (n=42) |
|---|---|---|---|
| B1 library | 0.29 | 0.42 | 0.41 |
| B2 nn1 | 0.12 | 0.19 | 0.19 |
| B2 nn3 | 0.27 | 0.36 | 0.43 |
| comp_stride | 0.38 | 0.45 | 0.45 |
| claude__claude-sonnet-5 | 0.69 | 0.73 | 0.77 |

### B2 nearest-swap check (swap partner is a system B2 copied from)

- B2 nn1: nearest partner is a source on 78/100 systems (random partner: 1); swap-near all 0.65, excluding those 0.07
- B2 nn2: nearest partner is a source on 80/100 systems (random partner: 1); swap-near all 0.68, excluding those 0.15
- B2 nn3: nearest partner is a source on 81/100 systems (random partner: 2); swap-near all 0.70, excluding those 0.17

### Models' coverage decomposition against all baselines (fractions of the expert list)

| Row | own | generic (fixed) | naming (templates) | mined (B1/B2) | beyond [95% CI] | union of all baselines |
|---|---|---|---|---|---|---|
| claude__claude-sonnet-5 (n=100) | 0.73 | 0.43 | 0.13 | 0.05 | 0.12 [0.09, 0.16] | 0.75 |
| claude__claude-haiku-4-5-20251001 (n=100) | 0.70 | 0.42 | 0.13 | 0.05 | 0.11 [0.08, 0.14] | 0.75 |
| codex__gpt-6.1-sol (n=100) | 0.66 | 0.37 | 0.12 | 0.04 | 0.13 [0.10, 0.16] | 0.75 |
| agy__gemini-4-neon-high (n=100) | 0.74 | 0.42 | 0.13 | 0.06 | 0.13 [0.10, 0.16] | 0.75 |
| agy__gemini-4-carbon-high (n=100) | 0.72 | 0.41 | 0.13 | 0.05 | 0.14 [0.11, 0.17] | 0.75 |
| agy__gemini-4-argon-high (n=100) | 0.73 | 0.40 | 0.13 | 0.05 | 0.14 [0.11, 0.18] | 0.75 |

Name-inferable (name-only outputs) is not split out: no model has name-only runs on all 100 systems.
