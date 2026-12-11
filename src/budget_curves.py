"""Coverage by output budget k (no new judge calls): cut each candidate list to its first k threats.

  python3 src/budget_curves.py > out/budget_curves.md

For k in 5, 10, 15, 20: own coverage (share of the expert list credited by the first k candidates), swap coverage
(same, against the random partner's list), and specificity = own - swap. Rows: six vendor-CLI models, the fixed
checklist, the two templates, the mined library B1 and the per-service library B3. Second judge, strict rule, 100
systems. A row with fewer than k threats uses all it has. Ordering inside a list is the generator's own.
"""
import json
import statistics as st
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from run import RUNS, systems  # noqa: E402

J = RUNS / "judge" / "nvidia__moonshotai__kimi-k3.1-pro__nothink" / "strict_v2"
S = systems(100)
ROWS = {"Claude Sonnet 5": "diagram/single/claude__claude-sonnet-5", "Claude Haiku 4.5": "diagram/single/claude__claude-haiku-4-5-20251001",
        "GPT-6.1 Sol": "diagram/single/codex__gpt-6.1-sol", "Gemini 4 Neon": "diagram/single/agy__gemini-4-neon-high",
        "Gemini 4 Carbon": "diagram/single/agy__gemini-4-carbon-high", "Gemini 4 Argon": "diagram/single/agy__gemini-4-argon-high",
        "Fixed checklist": "none/generic/fixed", "checklist_inst": "diagram/template/checklist_inst",
        "comp_stride": "diagram/template/comp_stride", "B1 mined library": "diagram/baseline/b1_library",
        "B3 per-service library": "diagram/baseline/service_lib"}
KS = (5, 10, 15, 20)


def cov(d, k):
    return sum(any(c < k for c in cs) for cs in d) / len(d)


print("| Row | " + " | ".join(f"k={k} own / swap / spec" for k in KS) + " |")
print("|---|" + "---|" * len(KS))
for name, rel in ROWS.items():
    cells = []
    for k in KS:
        o, r = [], []
        for s in S:
            p = J / rel / f"{s}.json"
            if p.exists():
                d = json.loads(p.read_text())
                o.append(cov(d["own"]["ref_cands"], k)); r.append(cov(d["random"]["ref_cands"], k))
        cells.append(f"{st.mean(o):.2f} / {st.mean(r):.2f} / {st.mean(o) - st.mean(r):.2f}")
    print(f"| {name} | " + " | ".join(cells) + " |")
