"""Judge validation with known answers.

For each system, a writer model (not the judge) turns the expert list into a candidate list:
  - half of the reference threats -> PARAPHRASE (should be matched)
  - the other half -> DECOY, either
      same_component: same component(s), different attack
      same_attack:    same attack, a different component of the same system
    (decoys should NOT be matched, in strict mode)
The candidate list is shuffled, then judged against the full reference list.

  python3 src/validate_judge.py --writer GLM-5.3 --judge deepseek-ai/DeepSeek-V4.1-Flash --n 30
"""
from __future__ import annotations

import argparse
import json
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import judge as J  # noqa: E402
from data import load  # noqa: E402
from generate import parse_json  # noqa: E402
from llm import River, Router  # noqa: E402
from run import jid, judge_extra, pmap, slug, systems  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "runs" / "validate"

KIND_RULE = {
    "paraphrase": ("Rewrite this threat in your own words as if an independent analyst found it: same "
                   "attack, same components, but different wording and sentence structure. Do not copy "
                   "phrases longer than three words."),
    "same_component": ("Write a DIFFERENT threat against the same component(s): a genuinely different "
                       "attack mechanism and goal that does not overlap with the original."),
    "same_attack": ("Write the same kind of attack, but against a DIFFERENT component of this system that "
                    "the original does not mention. Pick a component from the component list below."),
}


def write_item(client, writer, sc, t, kind):
    comps = sorted({c for x in sc.threats for c in x.components} - set(t.components))
    msg = (f"Original threat:\nname: {t.name}\ncomponents: {t.components}\ndetails: {t.how}\n\n"
           f"{KIND_RULE[kind]}\n" + (f"Other components in this system: {comps}\n" if kind == "same_attack" else "")
           + 'Output JSON only: {"name": str, "components": [str], "description": str (2-3 sentences), '
             '"stride": [str]}')
    r = client.chat(writer, [{"role": "user", "content": msg}], max_tokens=8000)
    obj = parse_json(r["text"])
    return {"name": obj["name"], "components": list(obj.get("components") or []),
            "description": obj.get("description", ""), "stride": obj.get("stride") or []}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--writer", default="GLM-5.3")
    ap.add_argument("--judge", default="deepseek-ai/DeepSeek-V4.1-Flash")
    ap.add_argument("--modes", default="lenient,strict")
    ap.add_argument("--n", type=int, default=30)
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--workers", type=int, default=12)
    ap.add_argument("--no-think", dest="no_think", action="store_true")
    ap.add_argument("--reasoning", default=None, help="droid -r level")
    a = ap.parse_args()
    client, sc = Router(), load()

    def build(s):
        p = OUT / "items" / slug(a.writer) / f"{s}.json"
        if p.exists():
            return
        rng = random.Random(f"{a.seed}-{s}")
        idx = list(range(len(sc[s].threats)))
        rng.shuffle(idx)
        half = len(idx) // 2
        plan = [(i, "paraphrase") for i in idx[:half]] + \
               [(i, rng.choice(["same_component", "same_attack"])) for i in idx[half:]]
        items = [{"ref": i, "kind": k, **write_item(client, a.writer, sc[s], sc[s].threats[i], k)}
                 for i, k in plan]
        rng.shuffle(items)
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(json.dumps(items, indent=1))

    def score(job):
        s, mode = job
        p = OUT / "judged" / jid(a) / mode / slug(a.writer) / f"{s}.json"
        if p.exists():
            return
        items = json.loads((OUT / "items" / slug(a.writer) / f"{s}.json").read_text())
        r = J.match(client, a.judge, sc[s].threats, items, mode,
                    extra=judge_extra(a))
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(json.dumps({"items": items, **r}, indent=1))

    names = systems(a.n, seed=a.seed)
    pmap(build, names, a.workers)
    pmap(score, [(s, m) for s in names for m in a.modes.split(",")], a.workers)

    for mode in a.modes.split(","):
        tally = {}
        for s in names:
            p = OUT / "judged" / jid(a) / mode / slug(a.writer) / f"{s}.json"
            if not p.exists():
                continue
            d = json.loads(p.read_text())
            for ci, it in enumerate(d["items"]):
                hit = ci in d["ref_cands"][it["ref"]]   # matched to ITS OWN source threat
                any_hit = any(ci in cs for cs in d["ref_cands"])
                t = tally.setdefault(it["kind"], [0, 0, 0])
                t[0] += hit
                t[1] += any_hit
                t[2] += 1
        print(f"\n[{mode}] judge={jid(a)} writer={a.writer}")
        for k, (h, ah, n) in sorted(tally.items()):
            print(f"  {k:15s} n={n:3d}  matched-to-source {h / n:.2f}   matched-to-any-ref {ah / n:.2f}")


if __name__ == "__main__":
    main()
