"""Orchestrate generation, judging and reporting.

  python3 src/run.py gen    --models M1,M2 --setups single,critic --input diagram --n 10
  python3 src/run.py judge  --judge MODEL --modes lenient,strict --n 10
  python3 src/run.py report [--judge MODEL]

Layout:
  runs/gen/{input}/{setup}/{model}/{system}.json        threats + trace
  runs/judge/{judge}/{mode}/{input}/{setup}/{model}/{system}.json   own / random / nearest
"""
from __future__ import annotations

import argparse
import json
import random
import statistics as st
import sys
import traceback
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import generate as G  # noqa: E402
import judge as J  # noqa: E402
from data import anonymise, deanonymise, load, swaps  # noqa: E402
from llm import River, Router  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
from data import DATASET  # noqa: E402
RUNS = ROOT / ("runs" if DATASET == "acse" else f"runs_{DATASET}")
slug = lambda m: m.replace("/", "__").replace(":", "__")  # ids like "droid:x" -> directory "droid__x" (no colons on disk, for Windows)
def judge_extra(a):
    e = dict(J.NO_THINK) if a.no_think else {}
    if getattr(a, "reasoning", None):
        e["reasoning"] = a.reasoning
    return e or None


jid = lambda a: slug(a.judge) + ("__nothink" if getattr(a, "no_think", False) else "") + (f"__r-{a.reasoning}" if getattr(a, "reasoning", None) else "")


def systems(n, seed=0):
    names = sorted(load())
    if n and n < len(names):
        names = sorted(random.Random(seed).sample(names, n))
    return names


def pmap(fn, items, workers):
    ok = fail = 0
    with ThreadPoolExecutor(workers) as ex:
        futs = {ex.submit(fn, it): it for it in items}
        for f in as_completed(futs):
            try:
                f.result()
                ok += 1
            except Exception as e:
                fail += 1
                print(f"[fail] {futs[f]}: {str(e)[:200]}", flush=True)
                if "--debug" in sys.argv:
                    traceback.print_exc()
    print(f"done: {ok} ok, {fail} failed", flush=True)


def cmd_gen(a):
    client, sc = Router(), load()
    jobs = []
    for setup in a.setups.split(","):
        inputs = ["none"] if setup in ("name_only", "generic") else a.input.split(",")
        models = ["fixed"] if setup == "generic" else a.models.split(",")
        for inp in inputs:
            for m in models:
                for s in systems(a.n):
                    jobs.append((setup, inp, m, s))

    def one(job):
        setup, inp, m, s = job
        out = RUNS / "gen" / inp / setup / slug(m) / f"{s}.json"
        if out.exists():
            return
        if setup == "generic":
            threats, trace = G.generic(), []
        else:
            g = G.Gen(client, m)
            threats, trace = G.SETUPS[setup](g, sc[s], inp), g.trace
            if inp == "anon":  # map "Lambda 3" etc. back to the real labels before judging
                threats = deanonymise(threats, anonymise(sc[s].diagram)[1])
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps({"system": s, "setup": setup, "input": inp, "model": m,
                                   "threats": threats, "trace": trace}, indent=1))
        print(f"[gen] {setup}/{inp}/{m}/{s}: {len(threats)} threats", flush=True)

    print(f"{len(jobs)} generation jobs")
    pmap(one, jobs, a.workers)


def cmd_judge(a):
    client, sc, sw = Router(), load(), swaps()
    keep = set(systems(a.n))
    files = sorted({p for g in a.glob.split(",") for p in (RUNS / "gen").glob(g)})
    jobs = [(p, mode) for p in files if p.stem in keep for mode in a.modes.split(",")]

    def one(job):
        p, mode = job
        rel = p.relative_to(RUNS / "gen")
        out = RUNS / "judge" / jid(a) / mode / rel
        if out.exists():
            return
        gen = json.loads(p.read_text())
        s = gen["system"]
        res = {}
        for kind, ref_sys in (("own", s), ("random", sw[s]["random"]), ("nearest", sw[s]["nearest"])):
            r = J.match(client, a.judge, sc[ref_sys].threats, gen["threats"], mode,
                        extra=judge_extra(a),
                        max_tokens=16000 if a.no_think else 32000)
            res[kind] = {"ref_system": ref_sys, "n_ref": len(sc[ref_sys].threats), **r}
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(res, indent=1))
        own = res["own"]["ref_cands"]
        print(f"[judge] {mode}/{rel}: own {sum(map(bool, own))}/{len(own)}", flush=True)

    print(f"{len(jobs)} judge jobs")
    pmap(one, jobs, a.workers)


def recall(ref_cands, k=None):
    return sum(any(k is None or c < k for c in cs) for cs in ref_cands) / len(ref_cands)


def boot_ci(xs, n=2000, seed=0):
    rng = random.Random(seed)
    ms = sorted(st.mean(rng.choices(xs, k=len(xs))) for _ in range(n))
    return ms[int(0.025 * n)], ms[int(0.975 * n)]


def cmd_report(a):
    rows = []
    for jdir in sorted((RUNS / "judge").iterdir()):
        if a.judge and not jdir.name.startswith(slug(a.judge)):
            continue
        groups = {}
        for p in jdir.rglob("*.json"):
            mode, inp, setup, model = p.relative_to(jdir).parts[:4]
            groups.setdefault((mode, inp, setup, model), []).append(json.loads(p.read_text()))
        for (mode, inp, setup, model), rs in sorted(groups.items()):
            per = {k: [] for k in ("own", "random", "nearest", "own@k", "nearest@k", "spec", "ncand",
                                  "prec_own", "swaponly")}
            for r in rs:
                k = r["own"]["n_ref"]
                per["own"].append(recall(r["own"]["ref_cands"]))
                per["random"].append(recall(r["random"]["ref_cands"]))
                per["nearest"].append(recall(r["nearest"]["ref_cands"]))
                per["own@k"].append(recall(r["own"]["ref_cands"], k))
                per["nearest@k"].append(recall(r["nearest"]["ref_cands"], k))
                per["spec"].append(per["own"][-1] - per["random"][-1])
                n = r["own"]["n_cand"] or 1
                hit_own = {c for cs in r["own"]["ref_cands"] for c in cs}
                hit_sw = {c for cs in r["random"]["ref_cands"] for c in cs}
                per["ncand"].append(r["own"]["n_cand"])
                per["prec_own"].append(len(hit_own) / n)
                per["swaponly"].append(len(hit_sw - hit_own) / n)
            m = {k: st.mean(v) for k, v in per.items()}
            lo, hi = boot_ci(per["spec"])
            rows.append({"judge": jdir.name, "mode": mode, "input": inp, "setup": setup,
                         "model": model.split("__")[-1], "n": len(rs), **m,
                         "share": m["spec"] / m["own"] if m["own"] else float("nan"),
                         "spec_ci": (lo, hi)})
    hdr = (f"{'mode':8s} {'input':7s} {'setup':11s} {'model':34s} {'n':>3s} {'#C':>4s} {'own':>5s} "
           f"{'rand':>5s} {'near':>5s} {'own@k':>5s} {'spec':>5s} {'95%CI':>13s} {'share':>5s} "
           f"{'prec':>5s} {'swpO':>5s}")
    cur = None
    for r in rows:
        if r["judge"] != cur:
            cur = r["judge"]
            print(f"\n== judge {cur}\n{hdr}")
        print(f"{r['mode']:8s} {r['input']:7s} {r['setup']:11s} {r['model'][:34]:34s} {r['n']:3d} "
              f"{r['ncand']:4.1f} {r['own']:5.2f} {r['random']:5.2f} {r['nearest']:5.2f} "
              f"{r['own@k']:5.2f} {r['spec']:5.2f} [{r['spec_ci'][0]:5.2f},{r['spec_ci'][1]:5.2f}] "
              f"{r['share']:5.2f} {r['prec_own']:5.2f} {r['swaponly']:5.2f}")
    (RUNS / "report.json").write_text(json.dumps(rows, indent=1))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["gen", "judge", "report"])
    ap.add_argument("--models", default="deepseek-ai/DeepSeek-V4.1-Flash")
    ap.add_argument("--setups", default="single")
    ap.add_argument("--input", default="diagram")
    ap.add_argument("--judge", default=None)
    ap.add_argument("--modes", default="lenient,strict")
    ap.add_argument("--n", type=int, default=10)
    ap.add_argument("--workers", type=int, default=8)
    ap.add_argument("--glob", default="**/*.json", help="judge: comma-separated globs under runs/gen")
    ap.add_argument("--debug", action="store_true")
    ap.add_argument("--no-think", dest="no_think", action="store_true")
    ap.add_argument("--reasoning", default=None, help="droid -r level")
    a = ap.parse_args()
    if a.cmd == "judge" and not a.judge:
        a.judge = "deepseek-ai/DeepSeek-V4.1-Flash"
    {"gen": cmd_gen, "judge": cmd_judge, "report": cmd_report}[a.cmd](a)
