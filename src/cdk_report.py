"""Does giving the model the CDK code (diagram + infrastructure-as-code) change what it adds?

  python3 src/cdk_report.py > out/cdk.md

Sonnet 5 (Claude Code), single prompt, input "full" (diagram + CDK) vs input "diagram", second judge, strict rule,
paired over systems. Reports own, swap, specificity, and the 'beyond' share against all eight model-free baselines
(fixed, checklist_inst, comp_stride, B1, B2 nn1-3, B3).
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
BASE = ["none/generic/fixed", "diagram/template/checklist_inst", "diagram/template/comp_stride",
        "diagram/baseline/b1_library", "diagram/baseline/b2_nn1", "diagram/baseline/b2_nn2", "diagram/baseline/b2_nn3",
        "diagram/baseline/service_lib"]
ARMS = {"diagram": "diagram/single/claude__claude-sonnet-5", "diagram + CDK": "full/single/claude__claude-sonnet-5"}


def load(rel, s):
    p = J / rel / f"{s}.json"
    return json.loads(p.read_text()) if p.exists() else None


def cov(d, kind):
    return {i for i, c in enumerate(d[kind]["ref_cands"]) if c}, d[kind]["n_ref"]


R = {}
for name, rel in ARMS.items():
    R[name] = {}
    for s in S:
        d = load(rel, s)
        b = [load(r, s) for r in BASE]
        if d is None or any(x is None for x in b):
            continue
        o, n = cov(d, "own")
        u = set().union(*[cov(x, "own")[0] for x in b])
        R[name][s] = {"own": len(o) / n, "rand": len(cov(d, "random")[0]) / n, "beyond": len(o - u) / n,
                      "ncand": d["own"]["n_cand"]}
both = sorted(set(R["diagram"]) & set(R["diagram + CDK"]))
print(f"n = {len(both)} systems with both arms\n")
print("| Input | own | swap (random) | specificity | beyond all 8 baselines | mean #candidates |\n|---|---|---|---|---|---|")
for name in ARMS:
    r = [R[name][s] for s in both]
    o, w = st.mean(x["own"] for x in r), st.mean(x["rand"] for x in r)
    print(f"| {name} | {o:.3f} | {w:.3f} | {o - w:.3f} | {st.mean(x['beyond'] for x in r):.3f} | {st.mean(x['ncand'] for x in r):.1f} |")
print("\nPaired, diagram + CDK minus diagram (mean [95% CI] over systems):")
for label, f in (("own", lambda x: x["own"]), ("specificity", lambda x: x["own"] - x["rand"]), ("beyond", lambda x: x["beyond"])):
    mu, lo, hi = boot([f(R["diagram + CDK"][s]) - f(R["diagram"][s]) for s in both])
    print(f"- {label}: {mu:+.3f} [{lo:+.3f}, {hi:+.3f}]")
