# Changes since the 9 December snapshot (commit `220f864f`), made 11-12 December 2026

Corrections from an external review. Tables were rebuilt with `make_tables.sh`; no new model or judge calls.

## Code
- `src/cdk_report.py`: swap coverage was divided by the system's own list length instead of the partner's. CDK
  specificity change is now -0.058 [-0.114, -0.003] (was -0.056 [-0.114, +0.002]); the CI now excludes zero.
- `src/judge.py`: a reply that leaves out reference rows is retried, and references still missing are recorded.
  Existing files: 2 strict and 9 lenient CNCF judgments by the direct-API GPT-5.4 mini were incomplete (11 and 22
  reference decisions). New `src/missing_report.py` -> `out/missing_decisions.md`: at most +0.024 own coverage for
  one row if every missing decision were a match. No conclusion changes.
- `src/budget_curves.py`: added Gemini 4 Carbon and Argon (the docstring said six model rows; four were listed).
- `make_tables.sh`: the judge-agreement table (paper Table 6) now compares the primary judge with the NVIDIA Kimi
  endpoint that scored every second-judge result (14,798 lenient / 14,733 strict decisions), not the paid pilot
  endpoint (5,791 / 5,903). The paid-endpoint comparison is still written, below it. Conclusions unchanged.
- `src/label_report.py`: kappa CIs use 4,000 resamples, as the paper states (was 2,000), and depend only on the
  pairs, not their order, so the same kappa has the same CI everywhere (was 0.57 [0.39, 0.74] and [0.40, 0.75]).

## Paper
- Pilot described as a seeded random sample (it was described as the alphabetically first 20); the 20 IDs are listed.
- "0.23-0.26 for the three 100-system rows" -> "0.23-0.27 for the six 100-system rows".
- Judge-agreement table and text updated to the NVIDIA endpoint; strict kappa range 0.63-0.74.
- All human-label kappa CIs updated to the 4,000-resample bootstrap (changes of at most 0.03).
- Date and provenance: dated 11 December; a new appendix paragraph says which results were added during and after
  the 4-6 December sprint.
- Softened: lenient rule called our approximation of common practice, not "the standard way"; "validated" ->
  "decoy-validated"; the beyond-baseline share is an upper bound; the generic share of expert lists is judge- and
  dataset-specific; C1 tested on two cloud datasets; the perturbation test is one model and two edits.

## Second pass: re-analyses of existing data and disclosures (11 December 2026)
- New `src/review2_stats.py` -> `out/review2.md` (no new calls), reported in a new appendix:
  - Equal budget: the baseline union capped at 20 threats. Models' specificity margin is unchanged (+0.29 to +0.35
    under the second judge), but the share no baseline reaches rises from 0.09-0.12 (full union, ~135 threats) to
    0.34-0.39. The paper now says the "one in ten" figure depends on the baseline budget.
  - Mined-baseline leakage: on the 19 systems whose swap partner was held out, B1/B2 specificity is unchanged.
  - Joint bootstrap over systems and both judges: all 12 model-over-template margins stay above zero.
  - Judge over-credit split by own/swap: on templates it is concentrated on own pairs (3/10 and 6/10 vs 0/10 and
    1/10), so template specificity is inflated; reported as a finding.
  - CNCF: exact sign-flip tests with Holm correction and threat weighting. The margin over CN inst is not
    significant after correction (0 of 14 rows, both judges); the abstract and Section 4.7 now say so.
- `src/review_stats.py`: H3 now includes the four planner-only generators (1 of 40 contrasts above zero, was 1 of 32).
- Filled the one missing comp_stride judgment (content-localization, second judge; three free calls). Every
  100-system comparison now has n = 100; the CDK result is now over 100 systems (specificity -0.059 [-0.114, -0.006]).
- New Figure 1 (`src/fig1_data.py` -> `out/fig1.md`): own vs swap on all 100 systems, both rules, both judges, with
  the templates. The nine-model pilot figure moved to an appendix.
- Template table (Table 4) regenerated from `out/templates.md`; several cells were from an earlier build.
- Disclosures added: the CNCF gold was transcribed by Claude Sonnet 5 (an evaluated model) and the CNCF component
  names were extracted by Kimi K3.1 Pro (the second judge); Higress's gold and input come from the same document;
  CN inst attaches 2.9 components per threat (CN stride 1); the nearest-partner import regex also counts imports in
  comments (an AST parser changes 7 of 100 partners); anonymisation renamed an import module in 17 diagrams
  (2 pilot systems).
- Error-corrected coverage was not computed: the human labels are pair-level and stratified on the judge's decision.
  It needs reference-level labels (listed in Future work).
- Sprint repository (not this one): the Exp 2 residual prompt dropped all checklist_inst rows by name
  de-duplication; recorded in that repository's ERRATA.md.

## Third pass: fourth review round (12 December 2026)

Paper
- Abstract, C2, Section 4.1, CNCF: "cannot separate" softened to "does not reliably separate"; the abstract's
  "upper bound" now gives the right reason (stronger lists would shrink it) and reports the margin over the
  per-service library (+0.11 to +0.17) next to the template margin.
- Equal budget now leads with the best single 20-threat list (B3; +0.11 to +0.17) and gives k = 5, 10, 15, 20,
  before the weaker round-robin cap (+0.29 to +0.35). The Conclusion no longer reads "one in three" as the
  equal-budget figure.
- Leakage: the "no effect" statement is replaced by a difference-in-differences check, which is inconclusive
  (up to about 0.13 of B1 specificity against the templates, none against the models); B3 is named the cleaner
  baseline.
- "Joint" CIs renamed "judge-choice" CIs; Limitations no longer says the CIs exclude all judge noise, and a
  two-endpoint repeat-draw estimate is added (per-output SD 0.137; row means differ by -0.05 to +0.06).
- Over-credit: "the margin is, if anything, understated" replaced by a hedged reading, with the share of
  judge-credited pairs that humans reject and Clopper-Pearson intervals.
- Section 3.3 now says the own/swap over-credit similarity holds for model outputs, not templates.
- Higress: the fixed cloud-native checklist alone covers 10/10 (second judge) and 9/10 (GPT-5.4 mini) of its
  threats, so its post-cutoff result says little about memorisation.
- CNCF: disclosed that the strict judge prompt mentions "the same AWS service"; incomplete-reply bounds now
  cover swap coverage too.
- Stale "n = 99" and the Table 4 caption removed (comp_stride is complete on 100 systems).
- Main text rewritten for readability (bullet lists turned into paragraphs, shorter sentences); numbers unchanged.

Code
- review2_stats.py: sections 6-9 (single-list equal budget, leakage DiD with three controls, two-endpoint
  judge noise, credit precision with Clopper-Pearson intervals); Holm-over-all column labelled.
- missing_report.py: scans every judge directory and bounds swap coverage as well as own coverage.
- decompose.py: a system is kept for the same-model name-only split even if another model's name-only file is
  missing (no output changed).
- make_tables.sh passes the pilot arguments to decompose.py explicitly; table numbers in comments and README fixed.
- run.py bootstrap uses 4,000 resamples, like the paper; generate.py marks the residual prompt as unused.
- Abstract gives the pooled budget (about 135 threats per system) next to "one in ten"; Appendix E counts all
  24 validated judge-rule combinations; the worked-example figure now sits next to Section 4.3 and the pilot
  figure under its appendix heading.
- Future work no longer asks for a template control in the perturbation test (Appendix I already runs comp_stride).
