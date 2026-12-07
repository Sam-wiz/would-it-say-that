"""Checklist row with one cached score per (checklist, reference list) pair: no new judge calls.

  python3 src/checklist_cached.py > out/checklist_cached.md

The fixed checklist is the same list for every system, so its coverage of reference list t should not depend on
which system's row asks. The judge files score it against list t up to three times (as t's own list, and as some
other system's random or nearest partner), and LLM noise makes those scores differ slightly. Here every use of list
t takes the own-list judgment of t. Over a derangement of all 100 systems, mean swap coverage then equals mean own
coverage exactly. Also reports how the six 100-system model rows' specificity margin over the checklist changes.
"""
import json
import statistics as st
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from data import swaps  # noqa: E402
from run import RUNS, systems  # noqa: E402
from tables import boot  # noqa: E402

S, SW = systems(100), swaps()
JUDGES = {"second judge (Kimi K3.1 Pro)": "nvidia__moonshotai__kimi-k3.1-pro__nothink",
          "GPT-5.4 mini, direct API": "kaggle__openai__gpt-5.4-mini-2026-03-17__r-low"}
MODELS = ["claude__claude-sonnet-5", "claude__claude-haiku-4-5-20251001", "codex__gpt-6.1-sol",
          "agy__gemini-4-neon-high", "agy__gemini-4-carbon-high", "agy__gemini-4-argon-high"]


def rec(rc):
    return sum(bool(c) for c in rc) / len(rc)


def load(j, mode, rel, s):
    p = RUNS / "judge" / j / mode / rel / f"{s}.json"
    return json.loads(p.read_text()) if p.exists() else None


for jn, j in JUDGES.items():
    for mode in ("strict_v2", "lenient"):
        fx = {s: load(j, mode, "none/generic/fixed", s) for s in S}
        own = {s: rec(d["own"]["ref_cands"]) for s, d in fx.items()}
        swap_orig = {s: rec(d["random"]["ref_cands"]) for s, d in fx.items()}
        swap_cached = {s: own[SW[s]["random"]] for s in S}
        print(f"## {jn}, {mode}\n")
        print(f"- checklist own {st.mean(own.values()):.3f}; swap as judged {st.mean(swap_orig.values()):.3f}; "
              f"swap with cached scores {st.mean(swap_cached.values()):.3f}")
        lo_hi = []
        for m in MODELS:
            ms = {s: load(j, mode, f"diagram/single/{m}", s) for s in S}
            ms = {s: rec(d["own"]["ref_cands"]) - rec(d["random"]["ref_cands"]) for s, d in ms.items() if d}
            a = boot([ms[s] - (own[s] - swap_orig[s]) for s in ms])
            b = boot([ms[s] - (own[s] - swap_cached[s]) for s in ms])
            lo_hi.append((a[0], b[0], b[1], b[2]))
            print(f"  - {m}: Δspecificity vs checklist as judged {a[0]:+.3f} [{a[1]:+.3f}, {a[2]:+.3f}]; "
                  f"cached {b[0]:+.3f} [{b[1]:+.3f}, {b[2]:+.3f}]")
        print(f"  - range as judged {min(x[0] for x in lo_hi):+.2f} to {max(x[0] for x in lo_hi):+.2f}; "
              f"cached {min(x[1] for x in lo_hi):+.2f} to {max(x[1] for x in lo_hi):+.2f}; "
              f"lowest cached CI bound {min(x[2] for x in lo_hi):+.2f}\n")
