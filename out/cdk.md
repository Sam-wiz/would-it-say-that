n = 99 systems with both arms

| Input | own | swap (random) | specificity | beyond all 8 baselines | mean #candidates |
|---|---|---|---|---|---|
| diagram | 0.735 | 0.170 | 0.566 | 0.102 | 18.9 |
| diagram + CDK | 0.669 | 0.159 | 0.510 | 0.094 | 17.9 |

Paired, diagram + CDK minus diagram (mean [95% CI] over systems):
- own: -0.066 [-0.113, -0.022]
- specificity: -0.056 [-0.114, +0.002]
- beyond: -0.008 [-0.024, +0.008]

### What changed in the outputs

| Input | threats | components matching no diagram node | threats citing code-level detail |
|---|---|---|---|
| diagram | 18.9 | 0.035 | 0.058 |
| diagram + CDK | 17.9 | 0.162 | 0.723 |

- Expert threats covered with the diagram but not with the CDK: 105 (87 also reached by a baseline); covered only with the CDK: 60 (48). Base rate: 386 of 447 diagram-arm covered threats are reached by a baseline.
- With the CDK, code-level threats credited for some expert threat: 354/1292 = 0.27
- With the CDK, other threats credited for some expert threat: 155/477 = 0.32
