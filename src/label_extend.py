"""Extend the blind labelling set with template-baseline pairs, then shuffle and renumber.

Keeps the existing pairs in key_<mode>.jsonl and adds N pairs from the model-free template rows
(diagram/template/{checklist_inst,comp_stride}) on the 20 pilot systems: half credited by a judge,
half plausible negatives (shared STRIDE category). Judge labels for every pair are recomputed for
every judge directory present now. Only run this before anyone has started labelling: pair ids change.

  python3 src/label_extend.py --n 60 && python3 src/label_tool.py --mode strict_v2
"""
import argparse
import csv
import json
import random
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from data import load  # noqa: E402
from run import RUNS, systems  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("--mode", default="strict_v2")
ap.add_argument("--n", type=int, default=60)
ap.add_argument("--seed", type=int, default=11)
ap.add_argument("--judges", default="nvidia__moonshotai__kimi-k3.1-pro__nothink,kaggle__openai__gpt-5.4-mini-2026-03-17__r-low")
a = ap.parse_args()
OUT, rng, sc = RUNS / "labels", random.Random(a.seed), load()
pilot = set(systems(20))
key_path = OUT / f"key_{a.mode}.jsonl"
old = [json.loads(x) for x in open(key_path)]
if any(p["gen_file"].startswith("diagram/template/") for p in old):
    sys.exit("key already contains template pairs")
for f in (key_path, OUT / f"pairs_{a.mode}.csv", OUT / f"label_tool_{a.mode}.html"):
    if f.exists():
        shutil.copy(f, f.with_name(f.stem + ".pre-extend" + f.suffix))

new = []
for variant in ("checklist_inst", "comp_stride"):
    pos, neg, seen = [], [], set()
    for jid in a.judges.split(","):
        base = RUNS / "judge" / jid / a.mode / "diagram" / "template" / variant
        for p in sorted(base.glob("*.json")):
            if p.stem not in pilot:
                continue
            rel = f"diagram/template/{variant}/{p.name}"
            gen = json.loads((RUNS / "gen" / rel).read_text())["threats"]
            res = json.loads(p.read_text())
            for kind in ("own", "random", "nearest"):
                ref = sc[res[kind]["ref_system"]].threats
                for i, cs in enumerate(res[kind]["ref_cands"]):
                    meta = {"gen_file": rel, "kind": kind, "ref_system": res[kind]["ref_system"], "ref_i": i}
                    for c in cs:
                        if (rel, kind, i, c) not in seen:
                            seen.add((rel, kind, i, c))
                            pos.append({**meta, "cand_i": c})
                    near = [c for c, t in enumerate(gen) if c not in cs and set(t.get("stride", [])) & set(ref[i].stride)]
                    if near:
                        neg.append({**meta, "cand_i": rng.choice(near)})
    neg = [x for x in neg if (x["gen_file"], x["kind"], x["ref_i"], x["cand_i"]) not in seen]
    rng.shuffle(pos)
    rng.shuffle(neg)
    half = a.n // 2
    new += pos[:half // 2] + neg[:half - half // 2]
    print(f"{variant}: {len(pos)} positive / {len(neg)} negative available")

others = [(d.name, m.name) for d in sorted((RUNS / "judge").iterdir()) if d.is_dir()
          for m in sorted(d.iterdir()) if m.is_dir()]


def label(judge, mode, pr):
    f = RUNS / "judge" / judge / mode / pr["gen_file"]
    if not f.exists():
        return None
    res = json.loads(f.read_text()).get(pr["kind"])
    if not res or res["ref_system"] != pr["ref_system"]:
        return None
    return int(pr["cand_i"] in res["ref_cands"][pr["ref_i"]])


pairs = [{k: p[k] for k in ("gen_file", "kind", "ref_system", "ref_i", "cand_i")} for p in old] + new
rng.shuffle(pairs)
with open(OUT / f"pairs_{a.mode}.csv", "w", newline="") as f, open(key_path, "w") as k:
    w = csv.writer(f)
    w.writerow(["pair_id", "reference_threat", "candidate_threat",
                "same_mechanism_and_target (1/0)", "same_broad_concern (1/0)", "notes"])
    for j, pr in enumerate(pairs):
        r = sc[pr["ref_system"]].threats[pr["ref_i"]]
        c = json.loads((RUNS / "gen" / pr["gen_file"]).read_text())["threats"][pr["cand_i"]]
        w.writerow([j, r.text(), f"{c['name']} — components: {', '.join(c['components'])}. {c['description']}", "", "", ""])
        k.write(json.dumps({"pair_id": j, **pr, "labels": {f"{jd}/{m}": label(jd, m, pr) for jd, m in others}}) + "\n")
print(f"{len(old)} old + {len(new)} template pairs = {len(pairs)} -> {key_path}")
