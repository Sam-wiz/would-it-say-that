# Human labels

## Agreement between the two humans (Cohen's kappa [bootstrap 95% CI])

| Pranav batch | Pairs | Strict | Lenient |
|---|---|---|---|
| all 120 | all | 0.40 [0.22, 0.58] n=120 | 0.36 [0.18, 0.52] n=120 |
| all 120 | model | 0.39 [0.18, 0.59] n=92 | 0.35 [0.16, 0.55] n=92 |
| all 120 | template | 0.43 [0.07, 0.76] n=28 | 0.36 [-0.08, 0.70] n=28 |
| 59-pair page | all | 0.48 [0.24, 0.69] n=59 | 0.35 [0.07, 0.60] n=59 |
| 59-pair page | model | 0.49 [0.17, 0.76] n=34 | 0.29 [-0.09, 0.64] n=34 |
| 59-pair page | template | 0.46 [0.08, 0.80] n=25 | 0.41 [-0.03, 0.78] n=25 |
| first 61 | all | 0.30 [0.01, 0.55] n=61 | 0.35 [0.11, 0.56] n=61 |
| first 61 | model | 0.31 [0.02, 0.57] n=58 | 0.36 [0.12, 0.59] n=58 |
| first 61 | template | -0.00 [-0.00, 0.00] n=3 | 0.00 [0.00, 0.00] n=3 |

Base rates on all 120: strict: Samrudh 0.24, Pranav 0.34; lenient: Samrudh 0.71, Pranav 0.64

Base rates on 59-pair page: strict: Samrudh 0.27, Pranav 0.41; lenient: Samrudh 0.76, Pranav 0.71

Base rates on first 61: strict: Samrudh 0.21, Pranav 0.28; lenient: Samrudh 0.66, Pranav 0.57

# Judges


## Judge vs adjudicated labels (the decision rule applies here)

| Judge | Rule | All | Model pairs | Template pairs | over-credit (judge yes, ref no) model / template | under-credit model / template |
|---|---|---|---|---|---|---|
| primary GPT-5.4 mini | strict | 0.48 [0.31, 0.64] n=92 | 0.48 [0.31, 0.64] n=92 | n=0 | 21/68 / - | 2/24 / - |
| primary GPT-5.4 mini | lenient | 0.52 [0.35, 0.68] n=92 | 0.52 [0.35, 0.68] n=92 | n=0 | 6/34 / - | 16/58 / - |
| Kimi K3.1 Pro | strict | 0.57 [0.39, 0.74] n=94 | 0.57 [0.35, 0.77] n=66 | 0.58 [0.18, 0.90] n=28 | 9/49 / 3/20 | 3/17 / 2/8 |
| Kimi K3.1 Pro | lenient | 0.46 [0.28, 0.64] n=94 | 0.48 [0.27, 0.67] n=66 | 0.43 [0.17, 0.71] n=28 | 5/25 / 0/6 | 12/41 / 8/22 |
| direct-API GPT-5.4 mini | strict | 0.44 [0.22, 0.64] n=73 | 0.51 [0.25, 0.75] n=45 | 0.34 [-0.03, 0.65] n=28 | 8/33 / 7/20 | 2/12 / 2/8 |
| direct-API GPT-5.4 mini | lenient | 0.37 [0.15, 0.61] n=46 | 0.44 [0.00, 0.78] n=18 | 0.34 [0.11, 0.59] n=28 | 2/8 / 0/6 | 3/10 / 10/22 |

## Single annotator: judge vs Samrudh, all 120 (as in LABEL_RULE.md)

| Judge | Rule | All | Model pairs | Template pairs | over-credit (judge yes, ref no) model / template | under-credit model / template |
|---|---|---|---|---|---|---|
| primary GPT-5.4 mini | strict | 0.37 [0.19, 0.54] n=92 | 0.37 [0.19, 0.54] n=92 | n=0 | 24/69 / - | 4/23 / - |
| primary GPT-5.4 mini | lenient | 0.20 [0.03, 0.39] n=92 | 0.20 [0.03, 0.39] n=92 | n=0 | 10/28 / - | 26/64 / - |
| Kimi K3.1 Pro | strict | 0.45 [0.25, 0.62] n=94 | 0.47 [0.25, 0.69] n=66 | 0.37 [-0.05, 0.73] n=28 | 10/48 / 5/22 | 5/18 / 2/6 |
| Kimi K3.1 Pro | lenient | 0.33 [0.15, 0.51] n=94 | 0.33 [0.11, 0.53] n=66 | 0.36 [0.05, 0.65] n=28 | 5/20 / 1/7 | 17/46 / 8/21 |
| direct-API GPT-5.4 mini | strict | 0.34 [0.15, 0.56] n=73 | 0.46 [0.19, 0.71] n=45 | 0.18 [-0.14, 0.51] n=28 | 9/34 / 9/22 | 2/11 / 2/6 |
| direct-API GPT-5.4 mini | lenient | 0.45 [0.22, 0.67] n=46 | 0.56 [0.11, 0.89] n=18 | 0.40 [0.16, 0.65] n=28 | 2/9 / 0/7 | 2/9 / 9/21 |

## Single annotator: judge vs Pranav, all 120

| Judge | Rule | All | Model pairs | Template pairs | over-credit (judge yes, ref no) model / template | under-credit model / template |
|---|---|---|---|---|---|---|
| primary GPT-5.4 mini | strict | 0.58 [0.40, 0.73] n=92 | 0.58 [0.40, 0.73] n=92 | n=0 | 16/62 / - | 3/30 / - |
| primary GPT-5.4 mini | lenient | 0.63 [0.46, 0.78] n=92 | 0.63 [0.46, 0.78] n=92 | n=0 | 4/35 / - | 13/57 / - |
| Kimi K3.1 Pro | strict | 0.66 [0.48, 0.82] n=94 | 0.58 [0.35, 0.78] n=66 | 0.85 [0.59, 1.00] n=28 | 8/47 / 0/17 | 4/19 / 2/11 |
| Kimi K3.1 Pro | lenient | 0.57 [0.40, 0.73] n=94 | 0.57 [0.35, 0.75] n=66 | 0.57 [0.30, 0.85] n=28 | 4/26 / 0/8 | 10/40 / 6/20 |
| direct-API GPT-5.4 mini | strict | 0.54 [0.33, 0.72] n=73 | 0.52 [0.25, 0.76] n=45 | 0.56 [0.21, 0.85] n=28 | 7/31 / 4/17 | 3/14 / 2/11 |
| direct-API GPT-5.4 mini | lenient | 0.54 [0.34, 0.74] n=46 | 0.67 [0.32, 1.00] n=18 | 0.46 [0.21, 0.72] n=28 | 0/6 / 0/8 | 3/12 / 8/20 |

Pairs needing adjudication (either rule, all 120): 56 (27 from the 59-pair page, 29 from the first 61)

## Strict errors by pair kind (judge vs adjudicated): own pairs inflate or deflate own coverage, random/nearest pairs the swap score

| Judge | Source | Kind | over-credit | under-credit |
|---|---|---|---|---|
| primary GPT-5.4 mini | model | own | 7/25 | 1/13 |
| primary GPT-5.4 mini | model | random | 4/17 | 0/6 |
| primary GPT-5.4 mini | model | nearest | 10/26 | 1/5 |
| Kimi K3.1 Pro | model | own | 4/18 | 1/9 |
| Kimi K3.1 Pro | model | random | 1/14 | 0/3 |
| Kimi K3.1 Pro | model | nearest | 4/17 | 2/5 |
| Kimi K3.1 Pro | template | own | 3/10 | 0/3 |
| Kimi K3.1 Pro | template | random | 0/2 | 0/0 |
| Kimi K3.1 Pro | template | nearest | 0/8 | 2/5 |
| direct-API GPT-5.4 mini | model | own | 2/12 | 1/8 |
| direct-API GPT-5.4 mini | model | random | 2/9 | 0/2 |
| direct-API GPT-5.4 mini | model | nearest | 4/12 | 1/2 |
| direct-API GPT-5.4 mini | template | own | 6/10 | 0/3 |
| direct-API GPT-5.4 mini | template | random | 0/2 | 0/0 |
| direct-API GPT-5.4 mini | template | nearest | 1/8 | 2/5 |

Human-vs-adjudicated (each annotator vs the adjudicated labels), strict / lenient:
  Samrudh: 0.67 [0.50, 0.81] n=120; 0.67 [0.52, 0.81] n=120
  Pranav: 0.71 [0.56, 0.83] n=120; 0.69 [0.54, 0.82] n=120
