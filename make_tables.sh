#!/usr/bin/env bash
# Rebuild every number in the paper from the judge files in runs/ and runs_cncf/ (no API calls).
#   bash make_tables.sh        -> out/*.md
set -euo pipefail
cd "$(dirname "$0")"
mkdir -p out
P=droid__gpt-5.4-mini__r-low                        # primary judge
K=nvidia__moonshotai__kimi-k3.1-pro__nothink         # second judge
G=kaggle__openai__gpt-5.4-mini-2026-03-17__r-low     # GPT-5.4 mini, direct API
KP=moonshotai__Kimi-K3.1-Pro__nothink               # second judge, paid endpoint (pilot appendix)

echo "ACSE-Eval tables (Tables 2, 3 and 5, appendix setups) per judge"
python3 src/tables.py --jid $P  --out out/acse_primary.md
python3 src/tables.py --jid $K  --out out/acse_kimi.md
python3 src/tables.py --jid $G  --out out/acse_gpt_direct.md
python3 src/tables.py --jid $KP --out out/acse_kimi_paid.md
echo "CNCF tables"
TM_DATASET=cncf python3 src/tables.py --jid $K --out out/cncf_kimi.md
TM_DATASET=cncf python3 src/tables.py --jid $G --out out/cncf_gpt_direct.md
echo "Component templates, order test, baseline union (Section 4.3, Table 4)"
python3 src/templates_report.py > out/templates.md
echo "Coverage decomposition and name-only split (20 pilot systems, shared-wrapper rows)"
for j in $K $G; do
  for m in strict_v2 lenient; do
    echo "## $j $m"; python3 src/decompose.py --jid $j --mode $m --n 20 --rows droid
    echo; python3 src/decompose.py --jid $j --mode $m --n 20 --rows droid --name-only; echo
  done
done > out/decompose.md
echo "Judge validation and agreement"
python3 src/validation_report.py > out/validation.md
{
  python3 src/judge_agreement.py --a $P --b $K                           # Table tab:judges (NVIDIA endpoint)
  python3 src/judge_agreement.py --a $P --b $KP                          # paid pilot endpoint, for comparison
  python3 src/judge_agreement.py --a $P --b $G                           # primary vs direct API
  python3 src/judge_agreement.py --a $KP --b $K --only /GLM-5.3/         # two Kimi endpoints
  TM_DATASET=cncf python3 src/judge_agreement.py --a $K --b $G           # CNCF
} > out/judge_agreement.md
python3 src/label_report.py > out/labels.md
echo "Baselines, per-service library, review analyses, swap-seed robustness"
python3 src/exp1_report.py > out/exp1.md
python3 src/b3_report.py > out/b3.md
python3 src/review_stats.py > out/review_stats.md
python3 src/swap_seeds.py report --seeds 0,1,2,3 > out/swap_seeds.md
python3 src/budget_curves.py > out/budget_curves.md
python3 src/cdk_report.py > out/cdk.md
python3 src/review2_stats.py > out/review2.md
python3 src/fig1_data.py > out/fig1.md
{ echo '# ACSE-Eval'; echo; python3 src/missing_report.py; echo '# CNCF'; echo; TM_DATASET=cncf python3 src/missing_report.py; } > out/missing_decisions.md
python3 src/checklist_cached.py > out/checklist_cached.md
TM_DATASET=cncf python3 src/cncf_baselines_report.py > out/cncf_baselines.md
python3 src/pytm_report.py > out/pytm.md
python3 src/perturb.py report --model codex:gpt-6.1-sol > out/perturb.md
python3 src/twostep_labels.py report | sed -n '/Two-step judge vs/,$p' > out/twostep_labels.md
echo "done -> out/"
