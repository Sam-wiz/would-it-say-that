"""Section 4.3 numbers: model rows vs the component templates (Table tab:templates and the text around it).

  python3 src/templates_report.py            # both judges, strict + lenient

Prints, per judge:
  - Table tab:templates: six vendor-CLI rows on 100 systems (own, share, paired specificity gap vs each
    template, beyond) and the three baselines;
  - pilot: specific share and paired specificity gaps of the nine pilot models vs the templates;
  - specificity@k for comp_stride under its shipped order, random orders, a STRIDE-frequency order
    (fit on the other systems' expert lists) and an oracle order (fit on the system's own expert list);
  - union of the three baselines, comp_stride's unique coverage, and the lenient beyond / union.
"""
import json
import random
import statistics as st
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from data import load  # noqa: E402
from run import RUNS, systems  # noqa: E402
from tables import NICE, boot  # noqa: E402

JUDGES = {"Second judge (Kimi K3.1 Pro)": "nvidia__moonshotai__kimi-k3.1-pro__nothink",
          "GPT-5.4 mini, direct API": "kaggle__openai__gpt-5.4-mini-2026-03-17__r-low"}
VENDOR = ["claude__claude-sonnet-5", "claude__claude-haiku-4-5-20251001", "codex__gpt-6.1-sol",
          "agy__gemini-4-neon-high", "agy__gemini-4-carbon-high", "agy__gemini-4-argon-high"]
PILOT = [m for m in NICE if m.startswith("droid__")]
BASE = {"fixed": "none/generic/fixed", "checklist_inst": "diagram/template/checklist_inst",
        "comp_stride": "diagram/template/comp_stride"}
ALL100, P20 = systems(100), systems(20)
SC = load()


def rec(rc, keep=None):
    return sum(any(keep is None or c in keep for c in cs) for cs in rc) / len(rc)


def load_rows(jid, mode, rel, sys_list):
    out = {}
    for s in sys_list:
        p = RUNS / "judge" / jid / mode / rel / f"{s}.json"
        if p.exists():
            out[s] = json.loads(p.read_text())
    return out


def metrics(d, keep=None):
    own, rnd = rec(d["own"]["ref_cands"], keep), rec(d["random"]["ref_cands"], keep)
    return {"own": own, "rand": rnd, "spec": own - rnd, "n": d["own"]["n_ref"],
            "cov": {i for i, cs in enumerate(d["own"]["ref_cands"]) if any(keep is None or c in keep for c in cs)}}


def cell(jid, mode, rel, sys_list):
    return {s: metrics(d) for s, d in load_rows(jid, mode, rel, sys_list).items()}


def mean(c, k):
    return st.mean(v[k] for v in c.values())


def share(c):
    return (mean(c, "own") - mean(c, "rand")) / mean(c, "own")


def gap(a, b, k="spec"):
    common = sorted(set(a) & set(b))
    return boot([a[s][k] - b[s][k] for s in common])


def fmt(t):
    return f"{t[0]:+.2f} [{t[1]:+.2f}, {t[2]:+.2f}]"


def beyond(m, bases):
    common = [s for s in m if all(s in b for b in bases.values())]
    rows = []
    for s in common:
        bu = set().union(*(b[s]["cov"] for b in bases.values()))
        n = m[s]["n"]
        rows.append((len(m[s]["cov"] - bu) / n, len(bu) / n))
    return st.mean(r[0] for r in rows), st.mean(r[1] for r in rows), [r[0] for r in rows]


def spec_at_k(d, order):
    """Cut the candidate list (in `order`) to its top |G_s| and score own and random swap on the same cut."""
    keep = set(order[:d["own"]["n_ref"]])
    return rec(d["own"]["ref_cands"], keep) - rec(d["random"]["ref_cands"], keep)


def stride_freq_order(s, threats):
    cnt = Counter(x for o in SC if o != s for t in SC[o].threats for x in (t.stride or []))
    score = [max((cnt[x] for x in (t.get("stride") or [])), default=0) for t in threats]
    return sorted(range(len(threats)), key=lambda i: (-score[i], i))


def oracle_order(d):
    """Greedy: next candidate is the one covering most not-yet-covered own references."""
    rc = d["own"]["ref_cands"]
    left, order, covered = set(range(d["own"]["n_cand"])), [], set()
    while left:
        best = max(sorted(left), key=lambda c: sum(1 for i, cs in enumerate(rc) if c in cs and i not in covered))
        order.append(best)
        left.discard(best)
        covered |= {i for i, cs in enumerate(rc) if best in cs}
    return order


for name, jid in JUDGES.items():
    print(f"\n# {name}\n")
    for mode in ("strict_v2", "lenient"):
        print(f"## {mode}\n")
        B = {k: cell(jid, mode, v, ALL100) for k, v in BASE.items()}
        print("| Row | n | own | share | Δspec vs checklist_inst | Δspec vs comp_stride | Δspec vs fixed | beyond | union |")
        print("|---|---|---|---|---|---|---|---|---|")
        for m in VENDOR:
            c = cell(jid, mode, f"diagram/single/{m}", ALL100)
            if not c:
                continue
            by, un, _ = beyond(c, B)
            print(f"| {NICE[m]} | {len(c)} | {mean(c, 'own'):.2f} | {share(c):.2f} | {fmt(gap(c, B['checklist_inst']))} | "
                  f"{fmt(gap(c, B['comp_stride']))} | {fmt(gap(c, B['fixed']))} | {by:.2f} | {un:.2f} |")
        for k, c in B.items():
            print(f"| {k} | {len(c)} | {mean(c, 'own'):.2f} | {share(c):.2f} | | | | | |")
        # comp_stride's unique contribution
        common = [s for s in ALL100 if all(s in b for b in B.values())]
        uniq = [len(B["comp_stride"][s]["cov"] - B["fixed"][s]["cov"] - B["checklist_inst"][s]["cov"]) / B["fixed"][s]["n"]
                for s in common]
        print(f"\ncomp_stride unique coverage (not fixed, not checklist_inst): {fmt(boot(uniq))[1:]}")

        BP = {k: {s: v for s, v in b.items() if s in P20} for k, b in B.items()}
        print(f"\nPilot (20 systems), nine models:")
        shares, gs, gi, unions, bys = [], [], [], [], []
        for m in PILOT:
            c = cell(jid, mode, f"diagram/single/{m}", P20)
            if not c:
                continue
            shares.append(share(c))
            gs.append(gap(c, BP["comp_stride"]))
            gi.append(gap(c, BP["checklist_inst"]))
            by, un, _ = beyond(c, BP)
            bys.append(by)
            unions.append(un)
        print(f"  shares {min(shares):.2f}-{max(shares):.2f}; templates' shares: comp_stride {share(BP['comp_stride']):.2f}, "
              f"checklist_inst {share(BP['checklist_inst']):.2f}")
        print(f"  Δspec vs comp_stride {min(g[0] for g in gs):+.2f} to {max(g[0] for g in gs):+.2f} "
              f"(CIs above zero: {sum(g[1] > 0 for g in gs)}/{len(gs)})")
        print(f"  Δspec vs checklist_inst {min(g[0] for g in gi):+.2f} to {max(g[0] for g in gi):+.2f} "
              f"(CIs including zero: {sum(g[1] <= 0 <= g[2] for g in gi)}/{len(gi)})")
        print(f"  beyond {min(bys):.2f}-{max(bys):.2f}; baseline union {min(unions):.2f}-{max(unions):.2f}")

        if mode != "strict_v2":
            continue
        # specificity@k and the order test, pilot only
        sk = []
        for m in PILOT:
            rows = load_rows(jid, mode, f"diagram/single/{m}", P20)
            sk.append(st.mean(spec_at_k(d, list(range(d["own"]["n_cand"]))) for d in rows.values()))
        cs = load_rows(jid, mode, BASE["comp_stride"], P20)
        gen = {s: json.loads((RUNS / "gen" / BASE["comp_stride"] / f"{s}.json").read_text())["threats"] for s in cs}
        shipped = st.mean(spec_at_k(d, list(range(d["own"]["n_cand"]))) for d in cs.values())
        rnd = []
        for seed in range(20):
            r = random.Random(seed)
            rnd.append(st.mean(spec_at_k(d, r.sample(range(d["own"]["n_cand"]), d["own"]["n_cand"])) for d in cs.values()))
        freq = st.mean(spec_at_k(d, stride_freq_order(s, gen[s])) for s, d in cs.items())
        orc = st.mean(spec_at_k(d, oracle_order(d)) for d in cs.values())
        print(f"\nspecificity@k, pilot: models {min(sk):.2f}-{max(sk):.2f}; comp_stride shipped {shipped:.2f}, "
              f"random orders mean {st.mean(rnd):.2f} (20 seeds, {sorted(rnd)[0]:.2f}-{sorted(rnd)[-1]:.2f}), STRIDE-frequency {freq:.2f}, oracle {orc:.2f}\n")
