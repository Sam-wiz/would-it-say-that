"""Figure 1 data: own vs random-swap coverage on all 100 ACSE-Eval systems, both judges, both rules (no API calls).

  python3 src/fig1_data.py > out/fig1.md      # the paper's Figure 1 coordinates are copied from this file
"""
import json
import statistics as st
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from run import RUNS, systems  # noqa: E402

JUDGES = {"Kimi K3.1 Pro": "nvidia__moonshotai__kimi-k3.1-pro__nothink",
          "GPT-5.4 mini, direct API": "kaggle__openai__gpt-5.4-mini-2026-03-17__r-low"}
ROWS = {"Checklist": "none/generic/fixed", "Template inst": "diagram/template/checklist_inst",
        "Template STRIDE": "diagram/template/comp_stride", "Sonnet 5": "diagram/single/claude__claude-sonnet-5",
        "Haiku 4.5": "diagram/single/claude__claude-haiku-4-5-20251001", "GPT-6.1 Sol": "diagram/single/codex__gpt-6.1-sol",
        "Gemini 4 Neon": "diagram/single/agy__gemini-4-neon-high", "Gemini 4 Carbon": "diagram/single/agy__gemini-4-carbon-high",
        "Gemini 4 Argon": "diagram/single/agy__gemini-4-argon-high"}
S = systems(100)


def cov(rc):
    return sum(map(bool, rc)) / len(rc)


for jn, jid in JUDGES.items():
    for mode in ("lenient", "strict_v2"):
        print(f"## {jn}, {mode}\n\n| Row | n | own | swap (random) |\n|---|---|---|---|")
        own, sw = [], []
        for name, rel in ROWS.items():
            ds = [json.loads(p.read_text()) for s in S if (p := RUNS / "judge" / jid / mode / rel / f"{s}.json").exists()]
            o, w = st.mean(cov(d["own"]["ref_cands"]) for d in ds), st.mean(cov(d["random"]["ref_cands"]) for d in ds)
            print(f"| {name} | {len(ds)} | {o:.2f} | {w:.2f} |")
            own.append(f"({o:.2f},{name})"); sw.append(f"({w:.2f},{name})")
        print(f"\nown: {' '.join(own)}\nswap: {' '.join(sw)}\n")
