# Judge-validation decision rule (fixed 2026-11-27, before two-annotator labels exist)

Timing: thresholds were fixed AFTER we saw single-annotator agreement on 120 hand-labelled pairs
(strict kappa: Kimi K3.1 Pro 0.45, primary GPT-5.4 mini 0.37, direct-API GPT-5.4 mini 0.32) and
BEFORE computing agreement with adjudicated two-annotator labels. Both are reported.

Reference labels: adjudicated two-annotator labels on the pairs both humans labelled by hand
(the 120 in labels_human120_samrudh.json). AI-imported labels are excluded. Adjudication is blind:
annotators see only the system, the expert threat and the candidate threat, never a judge's or an
AI's decision. Claude's earlier review of the first 106 labels saw judge decisions and is NOT used.

Statistic: Cohen's kappa, judge vs reference, strict rule, computed separately for each judge
(primary GPT-5.4 mini, Kimi K3.1 Pro, direct-API GPT-5.4 mini).

Rule, per judge:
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
