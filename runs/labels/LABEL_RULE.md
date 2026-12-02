# Judge-validation decision rule (fixed 2026-11-27, before two-annotator labels exist)

Timing: thresholds were fixed AFTER we saw single-annotator agreement (one annotator, hand labels only)
and BEFORE computing agreement with adjudicated two-annotator labels. Both are reported. Exactly what
was seen, strict rule, kappa [bootstrap 95% CI] on the pairs each judge has scored:
  primary GPT-5.4 mini    0.37 [0.19, 0.54]  n=92  (model pairs only; it never scored templates)
  Kimi K3.1 Pro           0.45 [0.25, 0.63]  n=94  (66 model pairs 0.47; 28 template pairs 0.37)
  direct-API GPT-5.4 mini 0.32 n=66 at first; 0.34 [0.14, 0.54] n=73 after its later re-scoring
                          (45 model pairs 0.46; 28 template pairs 0.18)
  lenient: primary 0.20, Kimi 0.33, direct-API 0.45 (n=46).
None of these used AI-imported labels.

Reference labels: adjudicated two-annotator labels on the same 120 pairs (92 model pairs, 28 template
pairs; ids in labels_human120_samrudh.json). Both annotators labelled all 120 pairs on label pages that
showed no judge output; pairs where they disagreed on either question were then adjudicated jointly
(label_tool_strict_v2_adjudicate.html). Labels imported from AI files (chatgpt.json, claude.json)
are excluded entirely. The 28 template pairs are too few for a firm model-vs-template comparison of
judge errors; that comparison is reported as indicative only.

Statistic: Cohen's kappa, judge vs reference, strict rule, computed separately for each judge
(primary GPT-5.4 mini, Kimi K3.1 Pro, direct-API GPT-5.4 mini).

Rule, per judge, applied to the point estimate; the 95% CI is always reported next to it:
- kappa >= 0.6: claims resting on that judge keep their current framing.
- 0.4 <= kappa < 0.6: hedge the strict-rule claims resting on that judge.
- kappa < 0.4: downgrade every claim resting on that judge; headline numbers move to a judge that passes.
- A claim stated "under both judges" keeps that wording only if both judges pass.
- If no judge passes: reframe the paper around judge unreliability.

Secondary analyses (reported whatever happens, not part of the rule):
- agreement between the two humans, per rule (strict and lenient);
- per judge, over-credit and under-credit rates, on model pairs vs the 60 template pairs;
- model-minus-template margins corrected for those per-source error rates, with rough intervals;
- single-annotator kappas as above.

Changes: 2026-12-02, the reference-label paragraph was reworded to describe how the second annotator's
labels were collected (two pages, 61 + 59 pairs). Thresholds, statistic and judges are unchanged.
The first version of this file (26 November, SHA-256 5a096e7b...) is LABEL_RULE.2026-11-26.md: same
thresholds and statistic; before the 28 November commit the single-annotator values were added, the
reference-set description reworded and "applied to the point estimate" added.
