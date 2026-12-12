# Would It Say That About Any System?

Code, generations, judge decisions and human labels for the paper
**"Would It Say That About Any System? Swap Tests Expose Generic Credit in LLM Threat-Model Evaluation"**
(Samrudh Vandakudari, Pranav Aggarwal). Paper source and PDF: `paper/`.

LLM threat models are usually scored by *coverage* of an expert threat list. We add three cheap controls
to ACSE-Eval (and ten CNCF projects): a **swap test** (score each output against a different system's
expert list), a **fixed checklist** of 20 generic STRIDE cloud threats, and two model-free **component
templates** that attach canned threats to the system's own components.

## Rebuild every table (no API calls)

```bash
bash make_tables.sh        # ~3 minutes, Python 3.10+, standard library only -> out/*.md
```

| Output | Paper |
|---|---|
| `out/acse_primary.md`, `out/acse_kimi.md`, `out/acse_gpt_direct.md` | Tables 2, 3 and 5 (ablation), agent setups (per judge) |
| `out/acse_kimi_paid.md` | Appendix: pilot with a different provider and judge |
| `out/cncf_kimi.md`, `out/cncf_gpt_direct.md` | CNCF section |
| `out/templates.md` | Component-template table, order test, baseline union |
| `out/decompose.md` | Coverage decomposition and name-only split |
| `out/validation.md` | Judge validation on paraphrases and near-miss decoys |
| `out/judge_agreement.md` | Judge-agreement table (primary judge vs the NVIDIA Kimi endpoint) and related kappas |
| `out/labels.md` | Human labels: annotator agreement, judges vs adjudicated labels (Appendix: Human labels) |
| `out/exp1.md` | Mined baselines (library, nearest-system transfer) vs the six 100-system model rows |
| `out/b3.md` | Hand-written per-service threat library vs models and other baselines |
| `out/review_stats.md` | H3 as a paired contrast; within-rule Kendall tau |
| `out/swap_seeds.md` | Margin over the templates under three further random derangements (Appendix: Swap-partner robustness) |
| `out/budget_curves.md` | Coverage and specificity when each list is cut to its first k threats (six 100-system model rows and five baselines) |
| `out/review2.md` | Equal-budget comparisons (capped union and single lists cut to k), mined-baseline leakage (raw and difference in differences), judge-choice bootstrap, repeat-draw judge noise from two Kimi endpoints, over-credit and credit precision by own/swap, CNCF permutation tests (Appendix: robustness analyses) |
| `out/fig1.md` | Figure 1 data: own vs swap on all 100 systems, both rules, both judges |
| `out/missing_decisions.md` | Judge replies that left out reference rows, for every judge, and how much counting them as matches could change own and swap coverage (Appendix: model versions) |
| `out/cdk.md` | Sonnet 5 given the CDK code as well as the diagram, vs diagram only, and what changed in the outputs (Appendix: CDK code) |
| `out/checklist_cached.md` | Fixed checklist with one cached judgment per reference list (own = swap by construction) |
| `out/cncf_baselines.md` | CNCF: cloud-native checklist, component-named checklist and per-component templates vs the models (both judges) |
| `out/pytm.md` | OWASP pytm 1.4.1 run on each diagram (no model) vs the models and baselines, 100 systems |
| `out/perturb.md` | Perturbation test: one component removed or added, GPT-6.1 Sol (Codex), 20 pilot systems, with comp_stride as a no-model control |
| `out/twostep_labels.md` | Two-step judge (component call, then mechanism call) vs the adjudicated human labels |
| `out/postcutoff_search.md` | Hand-written note, not produced by `make_tables.sh`: search for further post-cutoff CNCF threat models (none found) |

Corrections made after the 9 December snapshot (commit `220f864f`) are listed in `CHANGES.md`.

## Layout

- `src/`: generation (`run.py gen`), judging (`run.py judge`), judge validation, analysis scripts, the
  blind labelling tool. Model-free baselines (paper Table: model-free baselines): `template_baseline.py`
  (checklist_inst, comp_stride), `mined_baselines.py` (B1, B2; 5-fold, own list excluded),
  `service_library.py` (B3), `pytm_baseline.py`, `cncf_baselines.py`.
- `data/acse-eval/`: ACSE-Eval (100 AWS systems with expert threat models). `data/cncf/`: CNCF
  TAG-Security assessments.
- `runs/gen/<input>/<setup>/<model>/<system>.json`: generated threat lists.
- `runs/judge/<judge>/<rule>/<input>/<setup>/<model>/<system>.json`: per-reference judge decisions
  for the own list and the random and nearest swapped lists.
- `runs/validate/`: decoy and paraphrase items and the judges' decisions on them.
- `runs/labels/`: human-labelling pairs, the blind labelling page, human labels, and the agreement
  decision rule (`LABEL_RULE.md`). AI-suggested labels are excluded.
- `runs_cncf/`: the same for CNCF.

## Re-running generation or judging

This needs your own API access. Keys are read from files in `../river-keys/` (outside the repo) or the
directory in `RIVER_KEYS_DIR`, and are never included here. Agent CLIs (Claude Code, Codex,
Antigravity and one commercial agent CLI) must be installed and logged in. They expose no seed or
temperature control, so reruns will differ. Model identifiers and access dates are in the paper's
appendix.

## Licences

- Code (`src/`, `make_tables.sh`): MIT (`LICENSE`).
- ACSE-Eval data and everything derived from it (`data/acse-eval/`, `runs/`): CC BY-SA 4.0, as
  required by ACSE-Eval's licence (`LICENSE-DATA`).
- CNCF material (`data/cncf/`, `runs_cncf/`): CC BY 4.0, after the CNCF TAG-Security documentation.

Note: run directories name a model or judge by its id with `:` written as `__` (for example `droid:gpt-5.4-mini` is stored as `droid__gpt-5.4-mini`), so the repository clones on Windows. Pass ids with `:` to `src/run.py`; the code converts them.
