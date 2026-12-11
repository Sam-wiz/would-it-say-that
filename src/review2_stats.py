"""Second-review analyses from existing judge files (no new calls).

  python3 src/review2_stats.py > out/review2.md

1. Equal budget: the union of model-free baselines capped at 20 threats (round-robin over the baselines in a fixed
   order, each list in its own order, duplicates by name and components skipped) vs the six 100-system model rows.
2. Mined-baseline leakage: B1/B2 were built with 5-fold CV, so a system's random swap partner is usually in the
   training folds. Specificity on the systems whose partner is in the same (held-out) fold, vs the rest.
3. Joint bootstrap over systems and judges: margin of each 100-system row over each template, resampling systems
   and, for each resampled system, one of the two judges at random.
4. Judge over-credit on the human-labelled pairs, split by source (model / template) and by own vs swap.
5. CNCF: project-weighted and threat-weighted specificity gaps, exact sign-flip permutation p, Holm correction
   within each baseline (14 model rows) and over all tests. A fixed list's mean specificity is exactly 0 over a
   derangement when its judgments are consistent, so the CN and AWS checklist rows give the same gaps.
Strict rule unless stated.
"""
import contextlib
import io
import itertools
import json
import random
import statistics as st
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from run import ROOT, systems  # noqa: E402
from tables import boot  # noqa: E402

KIMI, GPT = "nvidia__moonshotai__kimi-k3.1-pro__nothink", "kaggle__openai__gpt-5.4-mini-2026-03-17__r-low"
JUDGES = {"Kimi K3.1 Pro": KIMI, "GPT-5.4 mini (direct)": GPT}
VENDOR = {"Claude Sonnet 5": "claude__claude-sonnet-5", "Claude Haiku 4.5": "claude__claude-haiku-4-5-20251001",
          "GPT-6.1 Sol": "codex__gpt-6.1-sol", "Gemini 4 Neon": "agy__gemini-4-neon-high",
          "Gemini 4 Carbon": "agy__gemini-4-carbon-high", "Gemini 4 Argon": "agy__gemini-4-argon-high"}
BASE = {"fixed": "none/generic/fixed", "checklist_inst": "diagram/template/checklist_inst",
        "comp_stride": "diagram/template/comp_stride", "B1": "diagram/baseline/b1_library",
        "B2 nn1": "diagram/baseline/b2_nn1", "B2 nn2": "diagram/baseline/b2_nn2", "B2 nn3": "diagram/baseline/b2_nn3",
        "B3": "diagram/baseline/service_lib"}
S = systems(100)


def runs(ds="acse"):
    return ROOT / ("runs" if ds == "acse" else f"runs_{ds}")


def J(jid, rel, s, mode="strict_v2", ds="acse"):
    p = runs(ds) / "judge" / jid / mode / rel / f"{s}.json"
    return json.loads(p.read_text()) if p.exists() else None


def G(rel, s, ds="acse"):
    p = runs(ds) / "gen" / rel / f"{s}.json"
    return json.loads(p.read_text())["threats"] if p.exists() else None


def cov(rc, keep=None):
    return sum(any(keep is None or c in keep for c in cs) for cs in rc) / len(rc)


def spec(d):
    return cov(d["own"]["ref_cands"]) - cov(d["random"]["ref_cands"])


def fmt(t):
    return f"{t[0]:+.3f} [{t[1]:+.3f}, {t[2]:+.3f}]"


# 1. Equal budget --------------------------------------------------------------------------------------------------
print("## 1. Equal budget: model rows vs the union of baselines capped at 20 threats (100 systems, strict)\n")
for jn, jid in JUDGES.items():
    names = [b for b in BASE if all(J(jid, BASE[b], s) for s in S)]
    print(f"### {jn}: baselines judged on all 100 systems: {', '.join(names)}\n")
    U = {}  # system -> {"cap": (own, swap), "all": (own, swap), "n_all": int}
    for s in S:
        js = {b: J(jid, BASE[b], s) for b in names}
        gs = {b: G(BASE[b], s) for b in names}
        allsel = {(b, i) for b in names for i in range(len(gs[b]))}
        sel, seen, ptr = [], set(), {b: 0 for b in names}
        while len(sel) < 20 and any(ptr[b] < len(gs[b]) for b in names):
            for b in names:
                while ptr[b] < len(gs[b]):
                    t = gs[b][ptr[b]]; ptr[b] += 1
                    key = (t["name"].strip().lower(), tuple(sorted(c.lower() for c in t["components"])))
                    if key not in seen:
                        seen.add(key); sel.append((b, ptr[b] - 1)); break
                if len(sel) == 20:
                    break

        def ucov(kind, keep):
            n = js[names[0]][kind]["n_ref"]
            return sum(any(i in js[b][kind]["ref_cands"][r] for b, i in keep) for r in range(n)) / n
        U[s] = {"cap": (ucov("own", sel), ucov("random", sel)), "all": (ucov("own", allsel), ucov("random", allsel)),
                "n_all": len(allsel), "own_sets": {k: {r for r in range(js[names[0]]["own"]["n_ref"])
                                                       if any(i in js[b]["own"]["ref_cands"][r] for b, i in keep)}
                                                   for k, keep in (("cap", sel), ("all", allsel))}}
    for k, lab in (("all", f"union of all {len(names)} (mean {st.mean(U[s]['n_all'] for s in S):.0f} threats)"),
                   ("cap", "union capped at 20")):
        o, w = st.mean(U[s][k][0] for s in S), st.mean(U[s][k][1] for s in S)
        print(f"- {lab}: own {o:.3f}, swap {w:.3f}, specificity {o - w:+.3f}")
    print("\n| Row | own | specificity | Δspec vs capped union | Δspec vs full union | beyond capped union | beyond full union |")
    print("|---|---|---|---|---|---|---|")
    for mn, m in VENDOR.items():
        d = {s: J(jid, f"diagram/single/{m}", s) for s in S}
        c = [s for s in S if d[s]]
        own = st.mean(cov(d[s]["own"]["ref_cands"]) for s in c)
        sp = [spec(d[s]) for s in c]
        gap = {k: boot([sp[i] - (U[s][k][0] - U[s][k][1]) for i, s in enumerate(c)]) for k in ("cap", "all")}
        bey = {}
        for k in ("cap", "all"):
            bey[k] = st.mean(sum(1 for r, cs in enumerate(d[s]["own"]["ref_cands"]) if cs and r not in U[s]["own_sets"][k])
                             / len(d[s]["own"]["ref_cands"]) for s in c)
        print(f"| {mn} (n={len(c)}) | {own:.3f} | {st.mean(sp):+.3f} | {fmt(gap['cap'])} | {fmt(gap['all'])} | "
              f"{bey['cap']:.3f} | {bey['all']:.3f} |")
    print()

# 2. Leakage ---------------------------------------------------------------------------------------------------------
print("## 2. Mined baselines: swap partner inside vs outside the training folds (Kimi, strict, 100 systems)\n")
from data import swaps  # noqa: E402
sw = swaps(0)
meta = {s: json.loads((runs() / "gen" / BASE["B1"] / f"{s}.json").read_text())["meta"] for s in S}
same = [s for s in S if meta[sw[s]["random"]]["fold"] == meta[s]["fold"]]
other = [s for s in S if s not in same]
print(f"Random partner in the same held-out fold (never seen in training) on {len(same)} systems; "
      f"in a training fold on {len(other)}.\n")
print("| Row | specificity, partner held out | specificity, partner in training | difference [95% CI] |\n|---|---|---|---|")
for b in ("B1", "B2 nn1", "B2 nn2", "B2 nn3", "comp_stride", "B3"):
    sp = {s: spec(J(KIMI, BASE[b], s)) for s in S}
    a, o = [sp[s] for s in same], [sp[s] for s in other]
    rng, diffs = random.Random(0), []
    for _ in range(4000):
        diffs.append(st.mean(rng.choices(a, k=len(a))) - st.mean(rng.choices(o, k=len(o))))
    diffs.sort()
    print(f"| {b} | {st.mean(a):+.3f} | {st.mean(o):+.3f} | {st.mean(a) - st.mean(o):+.3f} "
          f"[{diffs[100]:+.3f}, {diffs[3899]:+.3f}] |")
print("\nModel margin over B1 on the held-out-partner systems only:\n")
for mn, m in VENDOR.items():
    xs = [spec(J(KIMI, f"diagram/single/{m}", s)) - spec(J(KIMI, BASE["B1"], s)) for s in same
          if J(KIMI, f"diagram/single/{m}", s)]
    ys = [spec(J(KIMI, f"diagram/single/{m}", s)) - spec(J(KIMI, BASE["B1"], s)) for s in S
          if J(KIMI, f"diagram/single/{m}", s)]
    print(f"- {mn}: {fmt(boot(xs))} (n={len(xs)}); all systems {fmt(boot(ys))}")
print()

# 3. Joint bootstrap --------------------------------------------------------------------------------------------------
print("## 3. Margin over each template with judge noise: joint bootstrap over systems and the two judges (strict)\n")
print("| Row | template | Kimi only | GPT-5.4 mini only | joint (system and judge resampled) |\n|---|---|---|---|---|")
lo_joint = []
for mn, m in VENDOR.items():
    for t in ("checklist_inst", "comp_stride"):
        g = {}
        for jn, jid in JUDGES.items():
            g[jn] = {s: spec(J(jid, f"diagram/single/{m}", s)) - spec(J(jid, BASE[t], s)) for s in S
                     if J(jid, f"diagram/single/{m}", s) and J(jid, BASE[t], s)}
        c = sorted(set(g["Kimi K3.1 Pro"]) & set(g["GPT-5.4 mini (direct)"]))
        rng, ms = random.Random(0), []
        for _ in range(4000):
            ms.append(st.mean(g[rng.choice(list(JUDGES))][s] for s in rng.choices(c, k=len(c))))
        ms.sort()
        mu = st.mean((g["Kimi K3.1 Pro"][s] + g["GPT-5.4 mini (direct)"][s]) / 2 for s in c)
        lo_joint.append(ms[100])
        print(f"| {mn} | {t} | {fmt(boot([g['Kimi K3.1 Pro'][s] for s in c]))} | "
              f"{fmt(boot([g['GPT-5.4 mini (direct)'][s] for s in c]))} | {mu:+.3f} [{ms[100]:+.3f}, {ms[3899]:+.3f}] |")
print(f"\nJoint CIs above zero: {sum(x > 0 for x in lo_joint)} of {len(lo_joint)}.\n")

# 4. Over-credit by source and kind ------------------------------------------------------------------------------------
print("## 4. Judge over-credit on human-labelled pairs, by source and own vs swap (strict, adjudicated labels)\n")
with contextlib.redirect_stdout(io.StringIO()):
    import label_report as L  # noqa: E402
print("Cells: pairs the judge credits / pairs humans reject (over-credit), and pairs the judge rejects / pairs humans "
      "accept (under-credit).\n")
print("| Judge | source | own: over | swap: over | own: under | swap: under |\n|---|---|---|---|---|---|")
for jn, jid in L.JUDGES.items():
    for src in ("model", "template"):
        cells = []
        for err in (0, 1):
            for kind in ("own", "swap"):
                ids = [i for i, k in L.KEY.items() if L.SRC[i] == src and (k["kind"] == "own") == (kind == "own")
                       and L.ADJ[i]["same_mechanism_and_target"] == err]
                lab = [L.judge_label(jid, "strict_v2", L.KEY[i]) for i in ids]
                lab = [x for x in lab if x is not None]
                bad = sum(lab) if err == 0 else sum(1 - x for x in lab)
                cells.append(f"{bad}/{len(lab)}")
        print(f"| {jn} | {src} | " + " | ".join(cells) + " |")
print()

# 5. CNCF statistics ---------------------------------------------------------------------------------------------------
print("## 5. CNCF: project- and threat-weighted specificity gaps, sign-flip permutation, Holm (strict, 10 projects)\n")
CS = sorted(p.stem for p in (ROOT / "data" / "cncf" / "systems").glob("*.json"))
CB = {"CN checklist": "none/generic/fixed_cn", "CN inst": "diagram/template/cn_inst",
      "CN stride": "diagram/template/cn_stride", "AWS checklist": "none/generic/fixed"}


def hits(rc):
    return sum(map(bool, rc)), len(rc)


def perm_p(xs):
    obs = abs(sum(xs))
    n = sum(abs(sum(x * sg for x, sg in zip(xs, signs))) >= obs - 1e-12
            for signs in itertools.product((1, -1), repeat=len(xs)))
    return n / 2 ** len(xs)


for jn, jid in JUDGES.items():
    models = sorted(p.name for p in (runs("cncf") / "gen" / "diagram" / "single").iterdir()
                    if all(J(jid, f"diagram/single/{p.name}", s, ds="cncf") for s in CS))
    rows = []
    for b, brel in CB.items():
        bd = {s: J(jid, brel, s, ds="cncf") for s in CS}
        if not all(bd.values()):
            continue
        for m in models:
            md = {s: J(jid, f"diagram/single/{m}", s, ds="cncf") for s in CS}
            xs = [spec(md[s]) - spec(bd[s]) for s in CS]

            def tw(d):
                o = [hits(d[s]["own"]["ref_cands"]) for s in CS]
                r = [hits(d[s]["random"]["ref_cands"]) for s in CS]
                return sum(a for a, _ in o) / sum(n for _, n in o) - sum(a for a, _ in r) / sum(n for _, n in r)
            rows.append([b, m, st.mean(xs), tw(md) - tw(bd), perm_p(xs)])
    def holm(idx):
        out, run_max = {}, 0.0
        for rank, i in enumerate(sorted(idx, key=lambda i: rows[i][4])):
            run_max = max(run_max, min(1.0, (len(idx) - rank) * rows[i][4]))
            out[i] = run_max
        return out
    k = len(rows)
    adj_all = holm(range(k))
    adj_fam = {}
    for b in CB:
        adj_fam.update(holm([i for i, r in enumerate(rows) if r[0] == b]))
    print(f"### {jn}: {len(models)} model rows x {k // max(1, len(models))} baselines = {k} tests "
          f"(smallest attainable exact p with 10 projects: {2 / 1024:.4f})\n")
    print("| Baseline | gaps, project-weighted | gaps, threat-weighted | p < 0.05 unadjusted | Holm within baseline | Holm over all |")
    print("|---|---|---|---|---|---|")
    for b in CB:
        rs = [i for i, r in enumerate(rows) if r[0] == b]
        if rs:
            pw, tw_ = [rows[i][2] for i in rs], [rows[i][3] for i in rs]
            print(f"| {b} | {min(pw):+.2f} to {max(pw):+.2f} | {min(tw_):+.2f} to {max(tw_):+.2f} | "
                  f"{sum(rows[i][4] < 0.05 for i in rs)}/{len(rs)} | {sum(adj_fam[i] < 0.05 for i in rs)}/{len(rs)} | "
                  f"{sum(adj_all[i] < 0.05 for i in rs)}/{len(rs)} |")
    print()
