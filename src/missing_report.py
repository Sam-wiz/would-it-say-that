"""Judge replies that leave out reference rows (no API calls).

  TM_DATASET=cncf python3 src/missing_report.py > out/missing_decisions.md

Older judge files have no 'missing' field: a reference the judge did not return counts as not covered. This finds
those references from the raw reply and bounds each row's own coverage: as scored (left-out = miss) and with every
left-out reference counted as covered. Mean over systems, per judge and rule.
"""
import json
import re
import statistics as st
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from run import RUNS  # noqa: E402

JIDS = ["kaggle__openai__gpt-5.4-mini-2026-03-17__r-low", "nvidia__moonshotai__kimi-k3.1-pro__nothink"]


def returned(v):
    s = set()
    for row in v.get("raw") or []:
        if isinstance(row, dict):
            m = re.search(r"\d+", str(row.get("ref", "")))
            if m:
                s.add(int(m.group()) - 1)
    return s


for jid in JIDS:
    for mode in ("strict_v2", "lenient"):
        root = RUNS / "judge" / jid / mode
        if not root.exists():
            continue
        n_j = n_inc = n_miss = 0
        rows = {}
        for p in sorted(root.rglob("*.json")):
            d = json.loads(p.read_text())
            row = str(p.parent.relative_to(root))
            for kind, v in d.items():
                if not isinstance(v, dict) or "ref_cands" not in v or not v.get("n_cand"):
                    continue
                n = len(v["ref_cands"])
                miss = set(v["missing"]) if "missing" in v else set(range(n)) - returned(v)
                n_j += 1
                if miss:
                    n_inc += 1
                    n_miss += len(miss)
                if kind == "own":
                    hit = sum(1 for c in v["ref_cands"] if c)
                    rows.setdefault(row, []).append((hit / n, (hit + len(miss - {i for i, c in enumerate(v["ref_cands"]) if c})) / n))
        print(f"## {jid} / {mode}\n\n{n_inc} of {n_j} judgments incomplete, {n_miss} reference decisions missing.\n")
        changed = [(r, st.mean(a for a, _ in v), st.mean(b for _, b in v)) for r, v in rows.items()]
        changed = [c for c in changed if c[2] > c[1]]
        if changed:
            print("| Row | own coverage as scored | if every missing decision were a match | max change |\n|---|---|---|---|")
            for r, a, b in sorted(changed, key=lambda c: c[1] - c[2]):
                print(f"| {r} | {a:.3f} | {b:.3f} | +{b - a:.3f} |")
        else:
            print("No row's own coverage changes.")
        print()
