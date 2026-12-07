"""Swap-partner robustness: score rows against the random partner of other derangements (seeds 1..K).

  python3 src/swap_seeds.py judge --seeds 1,2,3 --workers 4      # judge calls (resumable, skips done files)
  python3 src/swap_seeds.py report --seeds 0,1,2,3               # specificity margin over comp_stride per seed

Seed 0 is the paper's derangement (already judged). For seed k, each row's candidate list is judged
against the expert list of data.swaps(seed=k)[s]["random"] with the same judge, rule and prompt; results go to
runs/judge/<jid>/strict_v2_swapseed<k>/<row>/<system>.json with the key "random" only.
"""
import argparse
import json
import statistics as st
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import judge as J  # noqa: E402
from data import load, swaps  # noqa: E402
from llm import Router  # noqa: E402
from run import RUNS, pmap, systems  # noqa: E402
from tables import boot  # noqa: E402

JUDGE, JID, MODE = "nvidia:moonshotai/kimi-k3.1-pro", "nvidia__moonshotai__kimi-k3.1-pro__nothink", "strict_v2"
ROWS = {"claude__claude-sonnet-5": "diagram/single/claude__claude-sonnet-5",
        "comp_stride": "diagram/template/comp_stride", "checklist_inst": "diagram/template/checklist_inst"}


def seed_dir(k):
    return RUNS / "judge" / JID / (MODE if k == 0 else f"{MODE}_swapseed{k}")


def cmd_judge(a):
    client, sc = Router(), load()
    jobs = [(k, name, rel, s) for k in map(int, a.seeds.split(",")) for name, rel in ROWS.items()
            for s in systems(100)]

    def one(job):
        k, name, rel, s = job
        out = seed_dir(k) / rel / f"{s}.json"
        if out.exists():
            return
        gp = RUNS / "gen" / rel / f"{s}.json"
        if not gp.exists():
            return
        ref = swaps(k)[s]["random"]
        r = J.match(client, JUDGE, sc[ref].threats, json.loads(gp.read_text())["threats"], MODE,
                    extra=dict(J.NO_THINK), max_tokens=16000)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps({"random": {"ref_system": ref, "n_ref": len(sc[ref].threats), **r}}))
        print(f"[swap{k}] {name}/{s}", flush=True)

    print(f"{len(jobs)} jobs")
    pmap(one, jobs, a.workers)


def cov(path, kind):
    if not path.exists():
        return None
    d = json.loads(path.read_text())[kind]
    return sum(bool(c) for c in d["ref_cands"]) / len(d["ref_cands"])


def cmd_report(a):
    seeds = list(map(int, a.seeds.split(",")))
    S = systems(100)
    print("## Strict specificity (own - random swap) by derangement seed, Kimi K3.1 Pro\n")
    print("| Row | " + " | ".join(f"seed {k}" for k in seeds) + " | mean over seeds |")
    print("|---|" + "---|" * (len(seeds) + 1))
    spec = {}
    for name, rel in ROWS.items():
        spec[name] = {}
        cells = []
        for k in seeds:
            v = {}
            for s in S:
                o, r = cov(seed_dir(0) / rel / f"{s}.json", "own"), cov(seed_dir(k) / rel / f"{s}.json", "random")
                if o is not None and r is not None:
                    v[s] = o - r
            spec[name][k] = v
            cells.append(f"{st.mean(v.values()):.3f} (n={len(v)})" if v else "")
        ks = [st.mean(spec[name][k].values()) for k in seeds if spec[name][k]]
        print(f"| {name} | " + " | ".join(cells) + f" | {st.mean(ks):.3f} |" if ks else f"| {name} | |")
    print("\n### Paired margin of each model row over comp_stride and checklist_inst (mean [95% CI] over systems)\n")
    for m in ("claude__claude-sonnet-5",):
        for base in ("comp_stride", "checklist_inst"):
            cells = []
            for k in seeds:
                c = sorted(set(spec[m][k]) & set(spec[base][k]))
                if c:
                    mu, lo, hi = boot([spec[m][k][s] - spec[base][k][s] for s in c])
                    cells.append(f"seed {k}: {mu:+.3f} [{lo:+.3f},{hi:+.3f}]")
            print(f"- {m} minus {base}: " + "; ".join(cells))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["judge", "report"])
    ap.add_argument("--seeds", default="1,2,3")
    ap.add_argument("--workers", type=int, default=4)
    a = ap.parse_args()
    {"judge": cmd_judge, "report": cmd_report}[a.cmd](a)
