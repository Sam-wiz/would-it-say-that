"""Does giving the model the CDK code (diagram + infrastructure-as-code) change what it adds?

  python3 src/cdk_report.py > out/cdk.md

Sonnet 5 (Claude Code), single prompt, input "full" (diagram + CDK) vs input "diagram", second judge, strict rule,
paired over systems. Reports own, swap, specificity, and the 'beyond' share against all eight model-free baselines
(fixed, checklist_inst, comp_stride, B1, B2 nn1-3, B3).
"""
import json
import re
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
        R[name][s] = {"own": len(o) / n, "rand": len(cov(d, "random")[0]) / cov(d, "random")[1], "beyond": len(o - u) / n,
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

# What changed in the outputs (no judge for the first three columns): list length, share of named components that
# match no diagram node, and share of threats citing code-level detail (camelCase props, IAM actions, wildcards, ARNs,
# construct ids). Then which expert threats were lost/gained, and how often code-level threats are credited.
from mined_baselines import NODES, match  # noqa: E402

CODE = re.compile(r"\b[a-z]+[A-Z][A-Za-z0-9]+\b|`|\b[A-Z][a-z]+[A-Z][A-Za-z]+(Role|Policy|Bucket|Function|Table|Queue|Topic|"
                  r"Key|Group)\b|\"\*\"|'\*'|\w+:\*|arn:aws|\b(s3|lambda|dynamodb|iam|kms):\w+")
GEN = RUNS / "gen"
F = {a: {"n": [], "off": [], "code": []} for a in ARMS}
lost = gained = lost_b = gained_b = cov_d = cov_d_b = 0
cred = {True: [0, 0], False: [0, 0]}
for s in both:
    js = {a: load(r, s) for a, r in ARMS.items()}
    ub = set().union(*[cov(load(r, s), "own")[0] for r in BASE])
    for a, rel in ARMS.items():
        T = json.loads((GEN / rel / f"{s}.json").read_text())["threats"]
        comps = [c for t in T for c in t.get("components", [])]
        nodes = NODES.get(s, [])
        off = [c for c in comps if not any(match(c, n["label"]) or match(c, n["class"]) for n in nodes)]
        is_code = [bool(CODE.search(" ".join([t["name"], t["description"], *t.get("components", [])]))) for t in T]
        F[a]["n"].append(len(T))
        F[a]["off"].append(len(off) / max(1, len(comps)))
        F[a]["code"].append(sum(is_code) / max(1, len(T)))
        if a == "diagram + CDK":
            used = {c for rc in js[a]["own"]["ref_cands"] for c in rc}
            for i, k in enumerate(is_code):
                cred[k][0] += i in used
                cred[k][1] += 1
    od, oc = cov(js["diagram"], "own")[0], cov(js["diagram + CDK"], "own")[0]
    lost += len(od - oc); gained += len(oc - od); lost_b += len((od - oc) & ub); gained_b += len((oc - od) & ub)
    cov_d += len(od); cov_d_b += len(od & ub)
print("\n### What changed in the outputs\n")
print("| Input | threats | components matching no diagram node | threats citing code-level detail |\n|---|---|---|---|")
for a in ARMS:
    print(f"| {a} | {st.mean(F[a]['n']):.1f} | {st.mean(F[a]['off']):.3f} | {st.mean(F[a]['code']):.3f} |")
print(f"\n- Expert threats covered with the diagram but not with the CDK: {lost} ({lost_b} also reached by a baseline); "
      f"covered only with the CDK: {gained} ({gained_b}). Base rate: {cov_d_b} of {cov_d} diagram-arm covered threats "
      "are reached by a baseline.")
for k, lab in ((True, "code-level"), (False, "other")):
    c, n = cred[k]
    print(f"- With the CDK, {lab} threats credited for some expert threat: {c}/{n} = {c / n:.2f}")
