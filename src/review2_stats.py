"""Second-review analyses from existing judge files (no new calls).

  python3 src/review2_stats.py > out/review2.md

1. Equal budget: the union of model-free baselines capped at 20 threats (round-robin over the baselines in a fixed
   order, each list in its own order, duplicates by name and components skipped) vs the six 100-system model rows.
2. Mined-baseline leakage: B1/B2 were built with 5-fold CV, so a system's random swap partner is usually in the
   training folds. Specificity on the systems whose partner is in the same (held-out) fold, vs the rest.
3. Judge-choice bootstrap: margin of each 100-system row over each template, resampling systems and, for each
   resampled system, one of the two judges at random. This captures the choice between two fixed judges, not the
   noise of repeated draws from one judge (see 8).
4. Judge over-credit on the human-labelled pairs, split by source (model / template) and by own vs swap.
5. CNCF: project-weighted and threat-weighted specificity gaps, exact sign-flip permutation p, Holm correction
   within each baseline (14 model rows) and over all tests. A fixed list's mean specificity is exactly 0 over a
   derangement when its judgments are consistent, so the CN and AWS checklist rows give the same gaps. With 10
   projects the smallest exact p is 2/1024, so Holm over all tests cannot reject; it is shown for completeness.
6. Equal budget against single lists: every row (models and baselines) cut to its first k threats, k = 5..20, and
   the model margin over B3 and over the best single baseline at each k (both judges).
7. Leakage as a difference in differences: (B1 or B2 minus comp_stride) on held-out-partner vs other systems, which
   removes the subset effect seen in baselines that cannot leak.
8. Repeat-draw judge noise: the same Kimi K3.1 Pro model judged the pilot rows through two endpoints (paid pilot and
   NVIDIA). Per-system specificity differences between the two estimate within-judge noise.
9. Precision of judge credits on human-labelled pairs, by source and side, with Clopper-Pearson 95% intervals.
   The labelled sample was drawn half from judge-credited and half from uncredited pairs, pooled over own and swap,
   so P(human rejects | judge credits) within a side is the quantity this sample estimates without reweighting.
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
print("## 3. Margin over each template with judge choice resampled: systems and one of the two judges per system (strict)\n")
print("| Row | template | Kimi only | GPT-5.4 mini only | judge-choice (system and judge resampled) |\n|---|---|---|---|---|")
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
print(f"\nJudge-choice CIs above zero: {sum(x > 0 for x in lo_joint)} of {len(lo_joint)}.\n")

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
    print("| Baseline | gaps, project-weighted | gaps, threat-weighted | p < 0.05 unadjusted | Holm within baseline | Holm over all (cannot reject at n=10) |")
    print("|---|---|---|---|---|---|")
    for b in CB:
        rs = [i for i, r in enumerate(rows) if r[0] == b]
        if rs:
            pw, tw_ = [rows[i][2] for i in rs], [rows[i][3] for i in rs]
            print(f"| {b} | {min(pw):+.2f} to {max(pw):+.2f} | {min(tw_):+.2f} to {max(tw_):+.2f} | "
                  f"{sum(rows[i][4] < 0.05 for i in rs)}/{len(rs)} | {sum(adj_fam[i] < 0.05 for i in rs)}/{len(rs)} | "
                  f"{sum(adj_all[i] < 0.05 for i in rs)}/{len(rs)} |")
    print()


# 6. Equal budget against single lists ---------------------------------------------------------------------------
def covk(rc, k):
    return sum(any(c < k for c in cs) for cs in rc) / len(rc)


def speck(d, k):
    return covk(d["own"]["ref_cands"], k) - covk(d["random"]["ref_cands"], k)


print("## 6. Equal budget against single lists: every row cut to its first k threats (100 systems, strict)\n")
print("Cut after judging (the judge saw the full list), so this approximates scoring a k-item list.\n")
SINGLE = ["checklist_inst", "comp_stride", "B1", "B3"]
for jn, jid in JUDGES.items():
    print(f"### {jn}: single baselines judged on all 100 systems: "
          f"{', '.join(b for b in SINGLE if all(J(jid, BASE[b], s) for s in S))}\n")
    print("| k | best single baseline (spec) | B3 spec | model specs | margin over B3, range of 6 models (CIs above 0) |"
          " margin over best single (CIs above 0) |")
    print("|---|---|---|---|---|---|")
    for k in (5, 10, 15, 20):
        bs = {b: {s: speck(J(jid, BASE[b], s), k) for s in S if J(jid, BASE[b], s)} for b in SINGLE}
        bs = {b: v for b, v in bs.items() if len(v) == len(S)}
        best = max(bs, key=lambda b: st.mean(bs[b].values()))
        ms, m3, mb = [], [], []
        for mn, m in VENDOR.items():
            d = {s: J(jid, f"diagram/single/{m}", s) for s in S}
            c = [s for s in S if d[s] and s in bs[best]]
            ms.append(st.mean(speck(d[s], k) for s in c))
            if "B3" in bs:
                m3.append(boot([speck(d[s], k) - bs["B3"][s] for s in c]))
            mb.append(boot([speck(d[s], k) - bs[best][s] for s in c]))
        b3 = (f"{st.mean(bs['B3'].values()):+.2f}", f"{min(x[0] for x in m3):+.2f} to {max(x[0] for x in m3):+.2f} "
              f"({sum(x[1] > 0 for x in m3)}/6)") if m3 else ("not judged", "not judged")
        print(f"| {k} | {best} ({st.mean(bs[best].values()):+.2f}) | {b3[0]} | "
              f"{min(ms):+.2f} to {max(ms):+.2f} | {b3[1]} | {min(x[0] for x in mb):+.2f} to {max(x[0] for x in mb):+.2f} "
              f"({sum(x[1] > 0 for x in mb)}/6) |")
    print()

# 7. Leakage as a difference in differences ----------------------------------------------------------------------
print("## 7. Mined-baseline leakage as a difference in differences (Kimi, strict, 100 systems)\n")
print(f"(row minus control) on the {len(other)} systems whose random partner is in a training fold, minus the same on "
      f"the {len(same)} whose partner is held out. Leakage would let the row copy the partner's threats, raise its swap "
      "coverage and lower its specificity, so it would make this negative. Three controls that cannot leak: "
      "comp_stride, B3, and the mean of the six model rows.\n")
mean6 = {s: st.mean(spec(J(KIMI, f"diagram/single/{m}", s)) for m in VENDOR.values()) for s in S}
CTRL = {"comp_stride": {s: spec(J(KIMI, BASE["comp_stride"], s)) for s in S},
        "B3": {s: spec(J(KIMI, BASE["B3"], s)) for s in S}, "6-model mean": mean6}
print("| Row | " + " | ".join(f"DiD vs {c} [95% CI]" for c in CTRL) + " |\n|---|" + "---|" * len(CTRL))


def did(dd):
    a, o = [dd[s] for s in same], [dd[s] for s in other]
    rng, diffs = random.Random(0), []
    for _ in range(4000):
        diffs.append(st.mean(rng.choices(o, k=len(o))) - st.mean(rng.choices(a, k=len(a))))
    diffs.sort()
    return f"{st.mean(o) - st.mean(a):+.3f} [{diffs[100]:+.3f}, {diffs[3899]:+.3f}]"


for b in ("B1", "B2 nn1", "B2 nn2", "B2 nn3", "comp_stride", "B3"):
    sb = {s: spec(J(KIMI, BASE[b], s)) for s in S}
    print(f"| {b} | " + " | ".join("—" if c == b else did({s: sb[s] - cv[s] for s in S}) for c, cv in CTRL.items()) + " |")
a6, o6 = [mean6[s] for s in same], [mean6[s] for s in other]
print(f"\nFor reference, the 6-model mean specificity is {st.mean(a6):+.3f} on held-out-partner systems and "
      f"{st.mean(o6):+.3f} on the others.\n")

# 8. Repeat-draw judge noise from two Kimi endpoints ---------------------------------------------------------------
print("## 8. Repeat-draw judge noise: Kimi K3.1 Pro through two endpoints (pilot rows, strict)\n")
KP = "moonshotai__Kimi-K3.1-Pro__nothink"
rels = sorted({str(p.parent.relative_to(ROOT / "runs" / "judge" / KP / "strict_v2"))
               for p in (ROOT / "runs" / "judge" / KP / "strict_v2").rglob("*.json")})
pairs, rowdiff, fixed_d = [], {}, {}
for rel in rels:
    for s in systems(20):
        a, b = J(KP, rel, s), J(KIMI, rel, s)
        if a and b:
            pairs.append((rel, s, spec(a), spec(b), cov(a["own"]["ref_cands"]), cov(b["own"]["ref_cands"])))
            rowdiff.setdefault(rel, []).append(spec(a) - spec(b))
dsp = [p[2] - p[3] for p in pairs]
dow = [p[4] - p[5] for p in pairs]
print(f"{len(pairs)} (row, system) outputs scored by both endpoints over {len(rowdiff)} rows.\n")
print(f"- Per-output specificity difference (paid minus NVIDIA): mean {st.mean(dsp):+.3f}, SD {st.pstdev(dsp):.3f}; "
      f"own coverage difference: mean {st.mean(dow):+.3f}, SD {st.pstdev(dow):.3f}.")
rm = [st.mean(v) for v in rowdiff.values() if len(v) >= 10]
print(f"- Row-mean specificity difference over rows with at least 10 shared systems ({len(rm)} rows): "
      f"{min(rm):+.3f} to {max(rm):+.3f}.")
sys_sd = st.pstdev([p[3] for p in pairs])
print(f"- For scale: SD of per-output specificity across outputs under one endpoint is {sys_sd:.3f}; the endpoint "
      f"difference adds about {st.pstdev(dsp) / 2 ** 0.5:.3f} of noise per single draw (SD of difference / sqrt 2).")
fx = {s: (spec(J(KP, "none/generic/fixed", s)), spec(J(KIMI, "none/generic/fixed", s))) for s in systems(20)
      if J(KP, "none/generic/fixed", s) and J(KIMI, "none/generic/fixed", s)}
print("\nModel minus fixed checklist (pilot single rows), resampling systems and, per system, one of the two endpoints:\n")
print("| Row | paid endpoint | NVIDIA endpoint | endpoint resampled |\n|---|---|---|---|")
for rel in rels:
    if not rel.startswith("diagram/single/"):
        continue
    g = {}
    for s in fx:
        a, b = J(KP, rel, s), J(KIMI, rel, s)
        if a and b:
            g[s] = (spec(a) - fx[s][0], spec(b) - fx[s][1])
    c = sorted(g)
    if len(c) < 10:
        continue
    rng, ms = random.Random(0), []
    for _ in range(4000):
        ms.append(st.mean(g[s][rng.randrange(2)] for s in rng.choices(c, k=len(c))))
    ms.sort()
    print(f"| {rel.split('/')[-1]} (n={len(c)}) | {fmt(boot([g[s][0] for s in c]))} | {fmt(boot([g[s][1] for s in c]))} | "
          f"{st.mean(x for s in c for x in g[s]) / 1:+.3f} [{ms[100]:+.3f}, {ms[3899]:+.3f}] |")
print()

# 9. Precision of judge credits, with Clopper-Pearson intervals ------------------------------------------------------
def _bcdf(k, n, p):
    from math import comb
    return sum(comb(n, i) * p ** i * (1 - p) ** (n - i) for i in range(k + 1))


def cp(k, n):
    if n == 0:
        return float("nan"), float("nan")

    def solve(f):
        lo, hi = 0.0, 1.0
        for _ in range(60):
            mid = (lo + hi) / 2
            lo, hi = (mid, hi) if f(mid) else (lo, mid)
        return (lo + hi) / 2
    lo = 0.0 if k == 0 else solve(lambda p: 1 - _bcdf(k - 1, n, p) < 0.025)
    hi = 1.0 if k == n else solve(lambda p: _bcdf(k, n, p) > 0.025)
    return lo, hi


print("## 9. Precision of judge credits on human-labelled pairs: P(humans reject | judge credits), Clopper-Pearson 95%\n")
print("| Judge | source | own | swap (random + nearest) |\n|---|---|---|---|")
for jn, jid in L.JUDGES.items():
    for src in ("model", "template"):
        cells = []
        for kind in ("own", "swap"):
            ids = [i for i, k in L.KEY.items() if L.SRC[i] == src and (k["kind"] == "own") == (kind == "own")]
            lab = [(L.judge_label(jid, "strict_v2", L.KEY[i]), L.ADJ[i]["same_mechanism_and_target"]) for i in ids]
            cred = [h for j, h in lab if j == 1]
            bad = sum(1 - h for h in cred)
            lo, hi = cp(bad, len(cred))
            cells.append(f"{bad}/{len(cred)} [{lo:.2f}, {hi:.2f}]" if cred else "0/0")
        print(f"| {jn} | {src} | " + " | ".join(cells) + " |")
print()
