"""Agreement between two judges on reference-level coverage decisions (Table tab:judges and Section 3.3).

  python3 src/judge_agreement.py --a droid__gpt-5.4-mini__r-low --b moonshotai__Kimi-K3.1-Pro__nothink
  TM_DATASET=cncf python3 src/judge_agreement.py --a ... --b ...

A decision is (output file, swap kind, reference index) -> covered or not. Only outputs both judges scored
are compared. Prints Cohen's kappa and percent agreement per rule and kind, and each judge's mean coverage.
"""
import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from run import RUNS  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("--a", required=True)
ap.add_argument("--b", required=True)
ap.add_argument("--modes", default="lenient,strict_v2")
ap.add_argument("--only", default="", help="restrict to output paths containing this substring, e.g. diagram/single/droid__")
a = ap.parse_args()


def kappa(x, y):
    n = len(x)
    po = sum(i == j for i, j in zip(x, y)) / n
    px, py = sum(x) / n, sum(y) / n
    pe = px * py + (1 - px) * (1 - py)
    return (po - pe) / (1 - pe) if pe < 1 else float("nan"), po


for mode in a.modes.split(","):
    A, B = RUNS / "judge" / a.a / mode, RUNS / "judge" / a.b / mode
    dec = {k: ([], []) for k in ("own", "random", "nearest")}
    files = 0
    for pa in sorted(A.rglob("*.json")):
        rel = pa.relative_to(A)
        pb = B / rel
        if not pb.exists() or a.only not in str(rel):
            continue
        da, db = json.loads(pa.read_text()), json.loads(pb.read_text())
        files += 1
        for k in dec:
            if k not in da or k not in db or da[k].get("ref_system") != db[k].get("ref_system"):
                continue
            for ra, rb in zip(da[k]["ref_cands"], db[k]["ref_cands"]):
                dec[k][0].append(int(bool(ra)))
                dec[k][1].append(int(bool(rb)))
    n = sum(len(v[0]) for v in dec.values())
    print(f"\n[{mode}] {a.a} vs {a.b}: {files} shared outputs, {n} decisions")
    for k, (x, y) in dec.items():
        if x:
            kp, po = kappa(x, y)
            print(f"  {k:8s} n={len(x):5d} kappa={kp:.2f} agree={po:.2f}  coverage A={sum(x) / len(x):.2f} B={sum(y) / len(y):.2f}")
    allx = [v for k in dec for v in dec[k][0]]
    ally = [v for k in dec for v in dec[k][1]]
    if allx:
        kp, po = kappa(allx, ally)
        print(f"  all      n={len(allx):5d} kappa={kp:.2f} agree={po:.2f}")
