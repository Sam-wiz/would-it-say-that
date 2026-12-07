## Second judge (Kimi K3.1 Pro), strict_v2 (10 CNCF projects)

| Row | own | swap | specificity |
|---|---|---|---|
| AWS checklist | 0.071 | 0.071 | +0.000 |
| CN checklist | 0.327 | 0.327 | +0.000 |
| CN inst | 0.518 | 0.029 | +0.489 |
| CN stride | 0.190 | 0.000 | +0.190 |
| 14 model rows | 0.580-0.724 | | +0.580-+0.724 |

- models minus AWS checklist: +0.58 to +0.72; CIs above zero 14/14
- models minus CN checklist: +0.58 to +0.72; CIs above zero 14/14
- models minus CN inst: +0.09 to +0.23; CIs above zero 6/14
- models minus CN stride: +0.39 to +0.53; CIs above zero 14/14
- union of the four baselines: own 0.588 (three CN baselines only 0.578); pooled over threats 0.462
- beyond all four baselines: 0.137-0.227 of the expert list (models' own 0.580-0.724)

## Second judge (Kimi K3.1 Pro), lenient (10 CNCF projects)

| Row | own | swap | specificity |
|---|---|---|---|
| AWS checklist | 0.881 | 0.881 | +0.000 |
| CN checklist | 0.947 | 0.955 | -0.008 |
| CN inst | 0.926 | 0.886 | +0.040 |
| CN stride | 0.591 | 0.402 | +0.189 |
| 14 model rows | 0.790-0.925 | | +0.146-+0.282 |

- models minus AWS checklist: +0.15 to +0.28; CIs above zero 14/14
- models minus CN checklist: +0.15 to +0.29; CIs above zero 14/14
- models minus CN inst: +0.11 to +0.24; CIs above zero 14/14
- models minus CN stride: -0.04 to +0.09; CIs above zero 0/14
- union of the four baselines: own 0.970 (three CN baselines only 0.961); pooled over threats 0.983
- beyond all four baselines: 0.000-0.005 of the expert list (models' own 0.790-0.925)

## GPT-5.4 mini, direct API, strict_v2 (10 CNCF projects)

| Row | own | swap | specificity |
|---|---|---|---|
| AWS checklist | 0.249 | 0.249 | +0.000 |
| CN checklist | 0.499 | 0.499 | +0.000 |
| CN inst | 0.416 | 0.067 | +0.349 |
| CN stride | 0.233 | 0.040 | +0.193 |
| 14 model rows | 0.495-0.665 | | +0.419-+0.610 |

- models minus AWS checklist: +0.42 to +0.61; CIs above zero 14/14
- models minus CN checklist: +0.42 to +0.61; CIs above zero 14/14
- models minus CN inst: +0.07 to +0.26; CIs above zero 8/14
- models minus CN stride: +0.23 to +0.42; CIs above zero 14/14
- union of the four baselines: own 0.644 (three CN baselines only 0.601); pooled over threats 0.659
- beyond all four baselines: 0.088-0.166 of the expert list (models' own 0.495-0.665)

## GPT-5.4 mini, direct API, lenient (10 CNCF projects)

| Row | own | swap | specificity |
|---|---|---|---|
| AWS checklist | 0.852 | 0.852 | +0.000 |
| CN checklist | 0.895 | 0.895 | +0.000 |
| CN inst | 0.834 | 0.796 | +0.038 |
| CN stride | 0.382 | 0.368 | +0.014 |
| 14 model rows | 0.708-0.820 | | +0.241-+0.364 |

- models minus AWS checklist: +0.24 to +0.36; CIs above zero 14/14
- models minus CN checklist: +0.24 to +0.36; CIs above zero 14/14
- models minus CN inst: +0.20 to +0.33; CIs above zero 14/14
- models minus CN stride: +0.23 to +0.35; CIs above zero 14/14
- union of the four baselines: own 0.956 (three CN baselines only 0.939); pooled over threats 0.971
- beyond all four baselines: 0.005-0.005 of the expert list (models' own 0.708-0.820)

