"""B3 (hand-written per-service library) vs the models and the other baselines (Kimi K3.1 Pro, strict_v2, 100 systems).

  python3 src/b3_report.py > out/b3.md
"""
import json
import statistics as st
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from run import RUNS, systems  # noqa: E402
from tables import boot  # noqa: E402

J = RUNS / "judge" / "nvidia__moonshotai__kimi-k3.1-pro__nothink" / "strict_v2"
S = systems(100)
MODELS = ["claude__claude-sonnet-5", "claude__claude-haiku-4-5-20251001", "codex__gpt-6.1-sol",
          "agy__gemini-4-neon-high", "agy__gemini-4-carbon-high", "agy__gemini-4-argon-high"]
BASE = {"fixed": "none/generic/fixed", "checklist_inst": "diagram/template/checklist_inst",
        "comp_stride": "diagram/template/comp_stride", "B1 library": "diagram/baseline/b1_library",
        "B2 nn1": "diagram/baseline/b2_nn1", "B2 nn2": "diagram/baseline/b2_nn2", "B2 nn3": "diagram/baseline/b2_nn3"}
ROWS = {**{m: f"diagram/single/{m}" for m in MODELS}, **BASE, "B3 service library": "diagram/baseline/service_lib"}


def rec(rc):
    return sum(bool(c) for c in rc) / len(rc)


def per(rel):
    out = {}
    for s in S:
        p = J / rel / f"{s}.json"
        if p.exists():
            d = json.loads(p.read_text())
            out[s] = {"own": rec(d["own"]["ref_cands"]), "rand": rec(d["random"]["ref_cands"]),
                      "near": rec(d["nearest"]["ref_cands"]),
                      "cov": {i for i, c in enumerate(d["own"]["ref_cands"]) if c}, "n": d["own"]["n_ref"]}
    return out


R = {k: per(v) for k, v in ROWS.items()}
m = lambda d, k: st.mean(x[k] for x in d.values())
print("| Row | n | own | swap rand | swap near | spec | share |\n|---|---|---|---|---|---|---|")
for k, d in R.items():
    o, r = m(d, "own"), m(d, "rand")
    print(f"| {k} | {len(d)} | {o:.2f} | {r:.2f} | {m(d, 'near'):.2f} | {o - r:.2f} | {(o - r) / o:.2f} |")
print("\n### Paired: model minus B3 (mean [95% CI] over systems)\n")
for mm in MODELS:
    c = sorted(set(R[mm]) & set(R["B3 service library"]))
    a = boot([R[mm][s]["own"] - R["B3 service library"][s]["own"] for s in c])
    b = boot([(R[mm][s]["own"] - R[mm][s]["rand"]) - (R["B3 service library"][s]["own"] - R["B3 service library"][s]["rand"]) for s in c])
    print(f"- {mm}: own {a[0]:+.2f} [{a[1]:+.2f},{a[2]:+.2f}]; specificity {b[0]:+.2f} [{b[1]:+.2f},{b[2]:+.2f}]")
print("\n### What B3 adds to the earlier baseline union (fraction of the expert list)\n")
rows = []
for s in S:
    if all(s in R[k] for k in BASE) and s in R["B3 service library"]:
        u = set().union(*(R[k][s]["cov"] for k in BASE))
        b3 = R["B3 service library"][s]["cov"]
        n = R["B3 service library"][s]["n"]
        rows.append((len(u) / n, len(u | b3) / n, len(b3 - u) / n))
print(f"n={len(rows)}; union of the seven earlier baselines {st.mean(r[0] for r in rows):.2f}; "
      f"with B3 {st.mean(r[1] for r in rows):.2f}; B3 alone adds {st.mean(r[2] for r in rows):.3f}")
print("\n### Models' 'beyond' against all eight baselines\n")
for mm in MODELS:
    xs = []
    for s in S:
        if s in R[mm] and all(s in R[k] for k in ROWS if k not in MODELS):
            u = set().union(*(R[k][s]["cov"] for k in ROWS if k not in MODELS))
            xs.append(len(R[mm][s]["cov"] - u) / R[mm][s]["n"])
    mu = boot(xs)
    print(f"- {mm}: beyond {mu[0]:.2f} [{mu[1]:.2f},{mu[2]:.2f}] (n={len(xs)})")
