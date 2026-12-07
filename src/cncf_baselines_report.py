"""CNCF: model rows vs the cloud-native baselines (src/cncf_baselines.py) and the AWS-flavoured checklist.

  TM_DATASET=cncf python3 src/cncf_baselines_report.py > out/cncf_baselines.md

Per judge and rule: own, random-swap and specificity for each baseline; per model row, paired specificity
gap over each baseline (mean [95% CI] over the 10 projects); coverage of the union of the four baselines and
the share of each model's own coverage that no baseline reaches ("beyond").
"""
import json
import statistics as st
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from data import load  # noqa: E402
from run import RUNS  # noqa: E402
from tables import boot  # noqa: E402

JUDGES = {"Second judge (Kimi K3.1 Pro)": "nvidia__moonshotai__kimi-k3.1-pro__nothink",
          "GPT-5.4 mini, direct API": "kaggle__openai__gpt-5.4-mini-2026-03-17__r-low"}
BASE = {"AWS checklist": "none/generic/fixed", "CN checklist": "none/generic/fixed_cn",
        "CN inst": "diagram/template/cn_inst", "CN stride": "diagram/template/cn_stride"}
S = sorted(load())


def get(jid, mode, rel, s):
    p = RUNS / "judge" / jid / mode / rel / f"{s}.json"
    return json.loads(p.read_text()) if p.exists() else None


def cov(rc):
    return sum(map(bool, rc)) / len(rc)


def main():
    models = sorted(p.name for p in (RUNS / "gen" / "diagram" / "single").iterdir())
    for jname, jid in JUDGES.items():
        for mode in ("strict_v2", "lenient"):
            rows = {}
            for name, rel in {**BASE, **{m: f"diagram/single/{m}" for m in models}}.items():
                d = {s: get(jid, mode, rel, s) for s in S}
                if all(d.values()):
                    rows[name] = d
            if not all(b in rows for b in BASE):
                print(f"## {jname}, {mode}: baselines not fully judged ({sorted(set(BASE) - set(rows))})\n")
                continue
            print(f"## {jname}, {mode} (10 CNCF projects)\n")
            print("| Row | own | swap | specificity |\n|---|---|---|---|")
            spec = {}
            for name, d in rows.items():
                o = {s: cov(d[s]["own"]["ref_cands"]) for s in S}
                r = {s: cov(d[s]["random"]["ref_cands"]) for s in S}
                spec[name] = {s: o[s] - r[s] for s in S}
                if name in BASE:
                    print(f"| {name} | {st.mean(o.values()):.3f} | {st.mean(r.values()):.3f} | "
                          f"{st.mean(spec[name].values()):+.3f} |")
            ms = [m for m in rows if m not in BASE]
            own = {m: st.mean(cov(rows[m][s]["own"]["ref_cands"]) for s in S) for m in ms}
            print(f"| {len(ms)} model rows | {min(own.values()):.3f}-{max(own.values()):.3f} | | "
                  f"{min(st.mean(spec[m].values()) for m in ms):+.3f}-{max(st.mean(spec[m].values()) for m in ms):+.3f} |")
            print()
            for b in BASE:
                gaps = [boot([spec[m][s] - spec[b][s] for s in S]) for m in ms]
                print(f"- models minus {b}: {min(g[0] for g in gaps):+.2f} to {max(g[0] for g in gaps):+.2f}; "
                      f"CIs above zero {sum(g[1] > 0 for g in gaps)}/{len(ms)}")
            union = {s: [any(rows[b][s]["own"]["ref_cands"][i] for b in BASE)
                         for i in range(len(rows["CN checklist"][s]["own"]["ref_cands"]))] for s in S}
            cn = {s: [any(rows[b][s]["own"]["ref_cands"][i] for b in BASE if b != "AWS checklist")
                      for i in range(len(union[s]))] for s in S}
            print(f"- union of the four baselines: own {st.mean(sum(u) / len(u) for u in union.values()):.3f} "
                  f"(three CN baselines only {st.mean(sum(u) / len(u) for u in cn.values()):.3f}); "
                  f"pooled over threats {sum(map(sum, union.values())) / sum(map(len, union.values())):.3f}")
            beyond = {m: st.mean(sum(bool(c) and not u for c, u in zip(rows[m][s]["own"]["ref_cands"], union[s]))
                                 / len(union[s]) for s in S) for m in ms}
            print(f"- beyond all four baselines: {min(beyond.values()):.3f}-{max(beyond.values()):.3f} of the expert "
                  f"list (models' own {min(own.values()):.3f}-{max(own.values()):.3f})\n")


if __name__ == "__main__":
    main()
