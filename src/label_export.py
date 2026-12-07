"""Export blind (reference, candidate) pairs for human labelling; judge labels go to a separate key file.

Sampling is stratified on the primary judge/mode: half judge-positive, half judge-negative-but-plausible
(candidate shares a STRIDE category with the reference). Own and swap pairs are mixed. Annotators see
neither the judge label nor whether the reference came from the same system. Each pair gets two human
labels: same mechanism+target (compare with strict_v2) and same broad concern (compare with lenient).

The key file stores, for every judge directory and mode that scored the same generation file, that
judge's label for the pair (None if it did not score it), so kappa can be computed per judge/mode.

  python3 src/label_export.py --jid 'droid__gpt-5.4-mini__r-low' --mode strict_v2 --n 200
  python3 src/label_export.py --score runs/labels/pairs_strict_v2_labelled.csv   # kappa per judge
  python3 src/label_export.py --score labels_strict_v2_sam.json labels_strict_v2_pranav.json  # + inter-annotator
"""
import argparse
import csv
import json
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from data import load  # noqa: E402
from run import RUNS  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("--jid", default="droid__gpt-5.4-mini__r-low", help="judge directory under runs/judge/")
ap.add_argument("--mode", default="strict_v2")
ap.add_argument("--n", type=int, default=200)
ap.add_argument("--seed", type=int, default=7)
ap.add_argument("--score", nargs="+", help="labelled CSV or label-tool JSON file(s) -> kappa per judge/mode (+ between annotators if 2)")
a = ap.parse_args()
OUT = RUNS / "labels"


def kappa(x, y):
    n = len(x)
    if not n:
        return float("nan")
    po = sum(i == j for i, j in zip(x, y)) / n
    px, py = sum(x) / n, sum(y) / n
    pe = px * py + (1 - px) * (1 - py)
    return (po - pe) / (1 - pe) if pe < 1 else float("nan")


def read_human(path):
    """{pair_id: {"strict": 0/1, "broad": 0/1}} from the CSV or the HTML tool's JSON export."""
    out = {}
    if path.endswith(".json"):
        d = json.load(open(path))
        for x in d["labels"]:
            if x["same_mechanism_and_target"] in (0, 1) and x["same_broad_concern"] in (0, 1):
                out[int(x["pair_id"])] = {"strict": x["same_mechanism_and_target"], "broad": x["same_broad_concern"]}
        return d.get("annotator", path), out
    for row in csv.DictReader(open(path)):
        s, b = row["same_mechanism_and_target (1/0)"].strip(), row["same_broad_concern (1/0)"].strip()
        if s in "01" and s and b in "01" and b:
            out[int(row["pair_id"])] = {"strict": int(s), "broad": int(b)}
    return path, out


if a.score:
    key = {r["pair_id"]: r for r in map(json.loads, open(OUT / f"key_{a.mode}.jsonl"))}
    annot = [read_human(f) for f in a.score]
    if len(annot) == 2:
        (na, ha), (nb, hb) = annot
        for hk in ("strict", "broad"):
            common = sorted(set(ha) & set(hb))
            x, y = [ha[i][hk] for i in common], [hb[i][hk] for i in common]
            print(f"{na} vs {nb} [{hk}] n={len(common)} agree={sum(p == q for p, q in zip(x, y)) / max(1, len(x)):.2f} "
                  f"kappa={kappa(x, y):.2f}")
        # consensus = pairs where both annotators agree
        human = {i: {hk: ha[i][hk] for hk in ("strict", "broad")} for i in set(ha) & set(hb)
                 if ha[i] == hb[i]}
        print(f"consensus pairs (both labels agree): {len(human)}")
    else:
        human = annot[0][1]
    print(f"{len(human)} labelled pairs used for judge agreement")
    for col in sorted({c for r in key.values() for c in r["labels"]}):
        for hk in ("strict", "broad"):
            xs = [(key[i]["labels"][col], h[hk]) for i, h in human.items() if key[i]["labels"].get(col) is not None]
            if xs:
                j, h = zip(*xs)
                agree = sum(p == q for p, q in xs) / len(xs)
                print(f"{col:55s} vs human-{hk:6s} n={len(xs):3d} agree={agree:.2f} kappa={kappa(j, h):.2f}")
    sys.exit()

rng, sc = random.Random(a.seed), load()
base = RUNS / "judge" / a.jid / a.mode
others = [(d.name, m.name) for d in sorted((RUNS / "judge").iterdir()) if d.is_dir()
          for m in sorted(d.iterdir()) if m.is_dir()]

pos, neg = [], []
for p in sorted(base.rglob("*.json")):
    rel = p.relative_to(base)
    gen_path = RUNS / "gen" / rel
    if not gen_path.exists():
        continue
    gen = json.loads(gen_path.read_text())["threats"]
    res = json.loads(p.read_text())
    for kind in ("own", "random", "nearest"):
        if kind not in res:
            continue
        ref = sc[res[kind]["ref_system"]].threats
        for i, cs in enumerate(res[kind]["ref_cands"]):
            meta = {"gen_file": str(rel), "kind": kind, "ref_system": res[kind]["ref_system"], "ref_i": i}
            for c in cs:
                pos.append({**meta, "cand_i": c})
            near = [c for c, t in enumerate(gen) if c not in cs and set(t.get("stride", [])) & set(ref[i].stride)]
            if near:
                neg.append({**meta, "cand_i": rng.choice(near)})

rng.shuffle(pos)
rng.shuffle(neg)
pairs = pos[:a.n // 2] + neg[:a.n - a.n // 2]
rng.shuffle(pairs)


def label(judge, mode, pr):
    f = RUNS / "judge" / judge / mode / pr["gen_file"]
    if not f.exists():
        return None
    res = json.loads(f.read_text()).get(pr["kind"])
    if not res or res["ref_system"] != pr["ref_system"]:
        return None
    return int(pr["cand_i"] in res["ref_cands"][pr["ref_i"]])


OUT.mkdir(parents=True, exist_ok=True)
with open(OUT / f"pairs_{a.mode}.csv", "w", newline="") as f, open(OUT / f"key_{a.mode}.jsonl", "w") as k:
    w = csv.writer(f)
    w.writerow(["pair_id", "reference_threat", "candidate_threat",
                "same_mechanism_and_target (1/0)", "same_broad_concern (1/0)", "notes"])
    for j, pr in enumerate(pairs):
        r = sc[pr["ref_system"]].threats[pr["ref_i"]]
        c = json.loads((RUNS / "gen" / pr["gen_file"]).read_text())["threats"][pr["cand_i"]]
        w.writerow([j, r.text(), f"{c['name']} — components: {', '.join(c['components'])}. {c['description']}",
                    "", "", ""])
        labels = {f"{jd}/{m}": label(jd, m, pr) for jd, m in others}
        k.write(json.dumps({"pair_id": j, **pr, "labels": labels}) + "\n")
print(f"{len(pairs)} pairs ({len(pos)} positive / {len(neg)} negative available) -> {OUT}")
