"""pytm (rule-based tool, src/pytm_baseline.py) vs the models and the model-free baselines, strict_v2, 100 systems.

  python3 src/pytm_report.py > out/pytm.md

Per judge: own / swap / specificity / share for each row; paired model minus pytm and pytm minus each template;
what pytm adds to the union of the other baselines the judge scored, and the models' "beyond" with pytm included.
Rows a judge did not score are left out of that judge's union.
"""
import json
import statistics as st
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from run import RUNS, systems  # noqa: E402
from tables import boot  # noqa: E402

JUDGES = {"Second judge (Kimi K3.1 Pro)": "nvidia__moonshotai__kimi-k3.1-pro__nothink",
          "GPT-5.4 mini, direct API": "kaggle__openai__gpt-5.4-mini-2026-03-17__r-low"}
S = systems(100)
MODELS = ["claude__claude-sonnet-5", "claude__claude-haiku-4-5-20251001", "codex__gpt-6.1-sol",
          "agy__gemini-4-neon-high", "agy__gemini-4-carbon-high", "agy__gemini-4-argon-high"]
BASE = {"fixed": "none/generic/fixed", "checklist_inst": "diagram/template/checklist_inst",
        "comp_stride": "diagram/template/comp_stride", "B1 library": "diagram/baseline/b1_library",
        "B2 nn1": "diagram/baseline/b2_nn1", "B2 nn2": "diagram/baseline/b2_nn2", "B2 nn3": "diagram/baseline/b2_nn3",
        "B3 service library": "diagram/baseline/service_lib"}
PYTM = "diagram/tool/pytm"


def rec(rc):
    return sum(bool(c) for c in rc) / len(rc)


def per(jdir, rel):
    out = {}
    for s in S:
        p = jdir / rel / f"{s}.json"
        if p.exists():
            d = json.loads(p.read_text())
            out[s] = {"own": rec(d["own"]["ref_cands"]), "rand": rec(d["random"]["ref_cands"]),
                      "cov": {i for i, c in enumerate(d["own"]["ref_cands"]) if c}, "n": d["own"]["n_ref"]}
    return out


def ci(xs):
    mu, lo, hi = boot(xs)
    return f"{mu:+.2f} [{lo:+.2f},{hi:+.2f}]"


for jname, jid in JUDGES.items():
    jdir = RUNS / "judge" / jid / "strict_v2"
    R = {"pytm": per(jdir, PYTM), **{k: per(jdir, v) for k, v in BASE.items()},
         **{m: per(jdir, f"diagram/single/{m}") for m in MODELS}}
    R = {k: v for k, v in R.items() if v}
    if "pytm" not in R:
        continue
    P = R["pytm"]
    print(f"## {jname}, strict_v2 (pytm judged on {len(P)} of 100 systems)\n")
    print("| Row | n | own | swap | specificity | share |\n|---|---|---|---|---|---|")
    for k, d in R.items():
        d = {s: v for s, v in d.items() if s in P}
        o, r = st.mean(x["own"] for x in d.values()), st.mean(x["rand"] for x in d.values())
        print(f"| {k} | {len(d)} | {o:.2f} | {r:.2f} | {o - r:+.2f} | {(o - r) / o if o else 0:.2f} |")
    spec = lambda k, s: R[k][s]["own"] - R[k][s]["rand"]
    print("\n### Paired specificity, mean [95% CI] over systems\n")
    for k in [k for k in ("fixed", "checklist_inst", "comp_stride", "B3 service library") if k in R]:
        c = sorted(set(P) & set(R[k]))
        print(f"- pytm minus {k}: {ci([spec('pytm', s) - spec(k, s) for s in c])} (n={len(c)})")
    for m in [m for m in MODELS if m in R]:
        c = sorted(set(P) & set(R[m]))
        print(f"- {m} minus pytm: specificity {ci([spec(m, s) - spec('pytm', s) for s in c])}; "
              f"own {ci([R[m][s]['own'] - P[s]['own'] for s in c])}")
    bases = [k for k in BASE if k in R]
    rows, beyond = [], {m: [] for m in MODELS if m in R}
    for s in P:
        if not all(s in R[k] for k in bases):
            continue
        u = set().union(*(R[k][s]["cov"] for k in bases))
        n = P[s]["n"]
        rows.append((len(u) / n, len(u | P[s]["cov"]) / n, len(P[s]["cov"] - u) / n))
        for m in beyond:
            if s in R[m]:
                beyond[m].append((len(R[m][s]["cov"] - u) / n, len(R[m][s]["cov"] - u - P[s]["cov"]) / n))
    print(f"\n### pytm and the baseline union ({', '.join(bases)})\n")
    print(f"- n={len(rows)}: union without pytm {st.mean(r[0] for r in rows):.3f}; with pytm "
          f"{st.mean(r[1] for r in rows):.3f}; pytm alone adds {st.mean(r[2] for r in rows):.3f}")
    for m, xs in beyond.items():
        print(f"- {m}: beyond {st.mean(x[0] for x in xs):.3f} -> {st.mean(x[1] for x in xs):.3f} with pytm (n={len(xs)})")
    print()
