"""Two analyses from existing judge files (no new calls): (1) H3 as a paired contrast, (2) within-rule Kendall tau.

  python3 src/review_stats.py > out/review_stats.md

(1) H3 says planner/critic raise own coverage more than specificity. Delta(own) - Delta(specificity) = Delta(random
swap coverage) vs the single prompt, paired over systems; H3 predicts it is > 0. (2) Kendall tau between the
nine pilot models' own-coverage ranking and their specificity ranking, within the strict and within the lenient rule.
"""
import json
import statistics as st
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from run import RUNS, systems  # noqa: E402
from tables import boot  # noqa: E402

JUDGES = {"primary GPT-5.4 mini": "droid__gpt-5.4-mini__r-low", "second judge (Kimi K3.1 Pro)": "nvidia__moonshotai__kimi-k3.1-pro__nothink"}
S = systems(20)


def cov(j, mode, rel, s, kind):
    p = RUNS / "judge" / j / mode / rel / f"{s}.json"
    if not p.exists():
        return None
    d = json.loads(p.read_text())
    return sum(bool(c) for c in d[kind]["ref_cands"]) / len(d[kind]["ref_cands"]) if kind in d else None


print("## H3 as a paired contrast: change in random-swap coverage vs single prompt (strict; > 0 supports H3)\n")
print("| Judge | Generator | Setup | n | Δown | Δswap = Δown − Δspec | [95% CI] |")
print("|---|---|---|---|---|---|---|")
KEEP = ("droid__", "claude__", "codex__", "agy__")  # the paper's rows; River-served development generators excluded
gens = sorted({p.name for x in ("planner", "critic") for p in (RUNS / "gen" / "diagram" / x).iterdir()
               if p.name.startswith(KEEP)})  # planner-only generators included
for jn, j in JUDGES.items():
    for g in gens:
        for setup in ("planner", "critic"):
            d_own, d_sw = [], []
            for s in S:
                a = [cov(j, "strict_v2", f"diagram/{x}/{g}", s, k) for x in ("single", setup) for k in ("own", "random")]
                if None not in a:
                    d_own.append(a[2] - a[0]); d_sw.append(a[3] - a[1])
            if len(d_own) >= 10:
                mu, lo, hi = boot(d_sw)
                print(f"| {jn} | {g} | {setup} | {len(d_own)} | {st.mean(d_own):+.3f} | {mu:+.3f} | [{lo:+.3f}, {hi:+.3f}] |")


def tau(x, y):
    n, c, d = len(x), 0, 0
    for i in range(n):
        for k in range(i + 1, n):
            u = (x[i] - x[k]) * (y[i] - y[k])
            c += u > 0; d += u < 0
    return (c - d) / (n * (n - 1) / 2)


print("\n## Within-rule Kendall τ across the nine pilot models (own coverage vs specificity)\n")
print("| Judge | Rule | τ(own, specificity) | n models |")
print("|---|---|---|---|")
for jn, j in JUDGES.items():
    for mode in ("strict_v2", "lenient"):
        own, spec = [], []
        for g in sorted(q for q in (RUNS / "gen" / "diagram" / "single").iterdir() if q.name.startswith("droid__")):
            xs = [(cov(j, mode, f"diagram/single/{g.name}", s, "own"), cov(j, mode, f"diagram/single/{g.name}", s, "random")) for s in S]
            xs = [x for x in xs if None not in x]
            if len(xs) == len(S):
                own.append(st.mean(a for a, _ in xs)); spec.append(st.mean(a - b for a, b in xs))
        if len(own) >= 5:
            print(f"| {jn} | {mode} | {tau(own, spec):.2f} | {len(own)} |")
