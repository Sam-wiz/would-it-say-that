n = 100 systems with both arms

| Input | own | swap (random) | specificity | beyond all 8 baselines | mean #candidates |
|---|---|---|---|---|---|
| diagram | 0.734 | 0.166 | 0.568 | 0.103 | 19.0 |
| diagram + CDK | 0.669 | 0.159 | 0.510 | 0.095 | 17.9 |

Paired, diagram + CDK minus diagram (mean [95% CI] over systems):
- own: -0.065 [-0.113, -0.021]
- specificity: -0.059 [-0.114, -0.006]
- beyond: -0.008 [-0.024, +0.008]

### What changed in the outputs

| Input | threats | components matching no diagram node | threats citing code-level detail |
|---|---|---|---|
| diagram | 19.0 | 0.035 | 0.059 |
| diagram + CDK | 17.9 | 0.162 | 0.723 |

- Expert threats covered with the diagram but not with the CDK: 107 (88 also reached by a baseline); covered only with the CDK: 62 (49). Base rate: 389 of 451 diagram-arm covered threats are reached by a baseline.
- With the CDK, code-level threats credited for some expert threat: 359/1306 = 0.27
- With the CDK, other threats credited for some expert threat: 155/482 = 0.32
