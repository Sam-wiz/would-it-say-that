"""Split each model's own coverage into what a model-free baseline already earns and what is left.

For every expert threat a model covers on its own system, under one judge and mode:
  generic    - the plain fixed checklist also covers it;
  naming     - not generic, but a component-templated baseline (checklist_inst or comp_stride) covers it;
  beyond     - covered only by the model.
With --name-only, `beyond` is split further (pilot systems only; name-only runs exist for the droid rows):
  name       - not generic or naming, but the SAME model given only the system's name also covers it;
  rest       - beyond and not name-inferable. `rest_any` instead removes anything ANY model's name-only
               output covers (an upper bound on name-inferability: more lists, more chances to match).
Reported as fractions of the system's expert list (they sum to own coverage), averaged over systems,
with a paired bootstrap CI for `beyond`. Systems need judge files for the model and all baselines.

  python3 src/decompose.py --jid nvidia__moonshotai__kimi-k3.1-pro__nothink --mode strict_v2
"""
import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from run import RUNS, systems  # noqa: E402
from tables import NICE, MODELS, boot  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("--jid", default="nvidia__moonshotai__kimi-k3.1-pro__nothink")
ap.add_argument("--mode", default="strict_v2")
ap.add_argument("--n", type=int, default=20)
ap.add_argument("--rows", default="droid")
ap.add_argument("--name-only", action="store_true")
a = ap.parse_args()
J = RUNS / "judge" / a.jid / a.mode
keep = set(systems(a.n))
BASE = {"generic": ["none/generic/fixed"], "naming": ["diagram/template/checklist_inst", "diagram/template/comp_stride"]}


def covered(rel, s, kind="own"):
    p = J / rel / f"{s}.json"
    if not p.exists():
        return None
    return {i for i, c in enumerate(json.loads(p.read_text())[kind]["ref_cands"]) if c}


NAME = sorted(p.name for p in (J / "none/name_only").iterdir() if p.name.startswith("droid__")) if a.name_only else []


def row(rel):
    out = {}
    model = rel.split("/")[-1]
    for s in sorted(keep):
        m = covered(rel, s)
        b = {k: [covered(r, s) for r in v] for k, v in BASE.items()}
        if m is None or any(x is None for v in b.values() for x in v):
            continue
        if a.name_only:
            own_name = covered(f"none/name_only/{model}", s)
            any_name = [covered(f"none/name_only/{x}", s) for x in NAME]
            if own_name is None:  # the same-model split needs only this model's name-only output
                continue
        n = json.loads((J / rel / f"{s}.json").read_text())["own"]["n_ref"]
        gen = set().union(*b["generic"])
        nam = set().union(*b["naming"]) - gen
        out[s] = {"own": len(m) / n, "generic": len(m & gen) / n, "naming": len(m & nam) / n,
                  "beyond": len(m - gen - nam) / n, "base_union": len(gen | nam) / n}
        if a.name_only:
            out[s].update(name=len((m & own_name) - gen - nam) / n, rest=len(m - gen - nam - own_name) / n,
                          rest_any=None if any(x is None for x in any_name)
                          else len(m - gen - nam - set().union(*any_name)) / n)
    return out


rows = [(m, f"diagram/single/{m}") for m in MODELS if m.startswith(tuple(a.rows.split(",")))]
if not a.name_only:
    rows += [(v, f"diagram/template/{v}") for v in ("checklist_inst", "comp_stride")]
if a.name_only:
    print(f"## {a.jid} {a.mode} (n<= {a.n}), beyond split by name-only outputs\n| Row | n | own | generic | naming "
          "| beyond | of which name-inferable (same model) | beyond, not name-inferable [95% CI] "
          "| beyond, not reached by any model's name-only [95% CI] |")
    print("|---|---|---|---|---|---|---|---|---|")
    for m, rel in rows:
        c = row(rel)
        if not c:
            continue
        M = lambda k: sum(v[k] for v in c.values()) / len(c)  # noqa: E731
        r1 = boot([v["rest"] for v in c.values()])
        r2 = boot([v["rest_any"] for v in c.values() if v["rest_any"] is not None])
        print(f"| {NICE.get(m, m)} | {len(c)} | {M('own'):.2f} | {M('generic'):.2f} | {M('naming'):.2f} | "
              f"{M('beyond'):.2f} | {M('name'):.2f} | {r1[0]:.2f} [{r1[1]:.2f}, {r1[2]:.2f}] | "
              f"{r2[0]:.2f} [{r2[1]:.2f}, {r2[2]:.2f}] |")
    sys.exit()
print(f"## {a.jid} {a.mode} (n<= {a.n})\n| Row | n | own | generic | naming | beyond [95% CI] | beyond / own | baselines' union |")
print("|---|---|---|---|---|---|---|---|")
for m, rel in rows:
    c = row(rel)
    if not c:
        continue
    M = lambda k: sum(v[k] for v in c.values()) / len(c)  # noqa: E731
    mu, lo, hi = boot([v["beyond"] for v in c.values()])
    print(f"| {NICE.get(m, m)} | {len(c)} | {M('own'):.2f} | {M('generic'):.2f} | {M('naming'):.2f} | "
          f"{mu:.2f} [{lo:.2f}, {hi:.2f}] | {M('beyond') / M('own'):.2f} | {M('base_union'):.2f} |")
