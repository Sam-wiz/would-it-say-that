"""Exp 1 report: mined model-free baselines (B1 library, B2 nearest-system transfer) vs the six all-100 model rows.

  python3 src/exp1_report.py --jid nvidia__moonshotai__kimi-k3.1-pro__nothink --mode strict_v2

Prints, per row: own, swap (random / nearest), specificity, share, specificity@k, and the paired
difference in own coverage vs every model row (decision rule: a baseline within 0.05 of the models'
own coverage becomes the headline). Then own coverage by train-similarity bucket, the B2 nearest-swap
check (partner = a system B2 copied from), and the models' coverage decomposition against all baselines.
"""
import argparse
import json
import statistics as st
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from data import swaps  # noqa: E402
from run import RUNS, systems  # noqa: E402
from tables import boot  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("--jid", default="nvidia__moonshotai__kimi-k3.1-pro__nothink")
ap.add_argument("--mode", default="strict_v2")
a = ap.parse_args()
J = RUNS / "judge" / a.jid / a.mode
S = systems(100)
SW = swaps()
MODELS = ["claude__claude-sonnet-5", "claude__claude-haiku-4-5-20251001", "codex__gpt-6.1-sol",
          "agy__gemini-4-neon-high", "agy__gemini-4-carbon-high", "agy__gemini-4-argon-high"]
BASE = {"fixed": "none/generic/fixed", "checklist_inst": "diagram/template/checklist_inst",
        "comp_stride": "diagram/template/comp_stride", "B1 library": "diagram/baseline/b1_library",
        "B2 nn1": "diagram/baseline/b2_nn1", "B2 nn2": "diagram/baseline/b2_nn2", "B2 nn3": "diagram/baseline/b2_nn3"}
ROWS = {**{m: f"diagram/single/{m}" for m in MODELS}, **BASE}


def rec(rc, k=None):
    return sum(any(k is None or c < k for c in cs) for cs in rc) / len(rc)


def per(rel):
    out = {}
    for s in S:
        p = J / rel / f"{s}.json"
        if not p.exists():
            continue
        d = json.loads(p.read_text())
        k = d["own"]["n_ref"]
        out[s] = {"own": rec(d["own"]["ref_cands"]), "rand": rec(d["random"]["ref_cands"]),
                  "near": rec(d["nearest"]["ref_cands"]),
                  "speck": rec(d["own"]["ref_cands"], k) - rec(d["random"]["ref_cands"], k),
                  "cov": {i for i, c in enumerate(d["own"]["ref_cands"]) if c}, "n": k}
    return out


def meta(rel, s):
    p = RUNS / "gen" / rel / f"{s}.json"
    return json.loads(p.read_text()).get("meta", {}) if p.exists() else {}


R = {name: per(rel) for name, rel in ROWS.items()}
m = lambda d, k: st.mean(x[k] for x in d.values())
print(f"## {a.jid} {a.mode}\n")
print("| Row | n | own | swap rand | swap near | spec | share | spec@k |")
print("|---|---|---|---|---|---|---|---|")
for name, d in R.items():
    if not d:
        print(f"| {name} | 0 | | | | | | |")
        continue
    o, r = m(d, "own"), m(d, "rand")
    print(f"| {name} | {len(d)} | {o:.2f} | {r:.2f} | {m(d, 'near'):.2f} | {o - r:.2f} | {(o - r) / o:.2f} | {m(d, 'speck'):.2f} |")

print("\n### Paired own-coverage gap, model minus baseline (decision rule: baseline within 0.05 = headline)\n")
for b in ["B1 library", "B2 nn1", "B2 nn2", "B2 nn3", "comp_stride"]:
    cells = []
    for mm in MODELS:
        c = sorted(set(R[mm]) & set(R[b]))
        if c:
            mu, lo, hi = boot([R[mm][s]["own"] - R[b][s]["own"] for s in c])
            cells.append(f"{mu:+.2f} [{lo:+.2f},{hi:+.2f}]")
    print(f"- {b}: " + "; ".join(cells))
    cells = []
    for mm in MODELS:
        c = sorted(set(R[mm]) & set(R[b]))
        if c:
            mu, lo, hi = boot([(R[mm][s]["own"] - R[mm][s]["rand"]) - (R[b][s]["own"] - R[b][s]["rand"]) for s in c])
            cells.append(f"{mu:+.2f} [{lo:+.2f},{hi:+.2f}]")
    print(f"  specificity gap: " + "; ".join(cells))

print("\n### Own coverage by max Jaccard to the training fold (near-duplicates act like partial leakage)\n")
sim = {s: meta(BASE["B1 library"], s).get("max_train_jaccard") for s in S}
buckets = [(0, 0.3), (0.3, 0.45), (0.45, 1.01)]
print("| Row | " + " | ".join(f"J {lo:.2f}-{min(hi, 1):.2f} (n={sum(lo <= (sim[s] or 0) < hi for s in S)})" for lo, hi in buckets) + " |")
print("|---|" + "---|" * len(buckets))
for name in ["B1 library", "B2 nn1", "B2 nn3", "comp_stride"] + MODELS[:1]:
    d = R[name]
    vals = []
    for lo, hi in buckets:
        xs = [d[s]["own"] for s in d if lo <= (sim[s] or 0) < hi]
        vals.append(f"{st.mean(xs):.2f}" if xs else "")
    print(f"| {name} | " + " | ".join(vals) + " |")

print("\n### B2 nearest-swap check (swap partner is a system B2 copied from)\n")
for b in ["B2 nn1", "B2 nn2", "B2 nn3"]:
    d = R[b]
    hit = [s for s in d if SW[s]["nearest"] in meta(BASE[b], s).get("sources", [])]
    hitr = [s for s in d if SW[s]["random"] in meta(BASE[b], s).get("sources", [])]
    clean = [s for s in d if s not in hit]
    print(f"- {b}: nearest partner is a source on {len(hit)}/{len(d)} systems (random partner: {len(hitr)}); "
          f"swap-near all {m(d, 'near'):.2f}, excluding those {st.mean(d[s]['near'] for s in clean):.2f}")

print("\n### Models' coverage decomposition against all baselines (fractions of the expert list)\n")
print("| Row | own | generic (fixed) | naming (templates) | mined (B1/B2) | beyond [95% CI] | union of all baselines |")
print("|---|---|---|---|---|---|---|")
for mm in MODELS:
    rows = []
    for s in R[mm]:
        b = {k: R[k].get(s) for k in BASE}
        if any(v is None for v in b.values()):
            continue
        n = R[mm][s]["n"]
        mc = R[mm][s]["cov"]
        gen = b["fixed"]["cov"]
        nam = (b["checklist_inst"]["cov"] | b["comp_stride"]["cov"]) - gen
        mined = (b["B1 library"]["cov"] | b["B2 nn1"]["cov"] | b["B2 nn2"]["cov"] | b["B2 nn3"]["cov"]) - gen - nam
        rows.append((len(mc) / n, len(mc & gen) / n, len(mc & nam) / n, len(mc & mined) / n,
                     len(mc - gen - nam - mined) / n, len(gen | nam | mined) / n))
    if rows:
        mu, lo, hi = boot([r[4] for r in rows])
        cols = [st.mean(r[i] for r in rows) for i in range(6)]
        print(f"| {mm} (n={len(rows)}) | {cols[0]:.2f} | {cols[1]:.2f} | {cols[2]:.2f} | {cols[3]:.2f} | "
              f"{mu:.2f} [{lo:.2f}, {hi:.2f}] | {cols[5]:.2f} |")
print("\nName-inferable (name-only outputs) is not split out: no model has name-only runs on all 100 systems.")
