"""Two-step judge (judge.match_twostep) on the 120 human-labelled pairs, against the adjudicated strict labels.

  python3 src/twostep_labels.py judge --workers 2     # only the (generation, reference) combinations behind the pairs
  python3 src/twostep_labels.py report                # kappa vs adjudicated labels, next to the one-call strict_v2 judge

Writes runs/judge/<jid>/twostep/<gen_file> with only the needed keys (own / random / nearest).
"""
import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import judge as J  # noqa: E402
from data import load  # noqa: E402
from llm import Router  # noqa: E402
from run import RUNS, pmap  # noqa: E402

JUDGE, JID = "nvidia:moonshotai/kimi-k3.1-pro", "nvidia__moonshotai__kimi-k3.1-pro__nothink"
LAB = RUNS / "labels"
KEY = [json.loads(l) for l in open(LAB / "key_strict_v2_human120.jsonl")]


def cmd_judge(a):
    client, sc = Router(), load()
    jobs = sorted({(k["gen_file"], k["kind"], k["ref_system"]) for k in KEY})

    def one(job):
        gf, kind, ref = job
        out = RUNS / "judge" / JID / "twostep" / gf
        d = json.loads(out.read_text()) if out.exists() else {}
        if kind in d:
            return
        gen = json.loads((RUNS / "gen" / gf).read_text())
        r = J.match(client, JUDGE, sc[ref].threats, gen["threats"], "twostep", extra=dict(J.NO_THINK))
        d = json.loads(out.read_text()) if out.exists() else {}  # re-read: another worker may share the file
        d[kind] = {"ref_system": ref, "n_ref": len(sc[ref].threats), **r}
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(d, indent=1))
        print(f"[twostep] {kind} {gf}", flush=True)

    # one worker per generation file, so two kinds never race on the same output file
    by_file = {}
    for j in jobs:
        by_file.setdefault(j[0], []).append(j)
    print(f"{len(jobs)} judge jobs over {len(by_file)} files")
    pmap(lambda js: [one(j) for j in js], list(by_file.values()), a.workers)


def cmd_report(a):
    import label_report as L  # prints its own tables on import; we only need its references
    ref = L.ADJ
    print("\n\n# Two-step judge vs adjudicated strict labels (120 pairs)\n")
    print("| Judge | All | Model pairs | Template pairs | over-credit model / template | under-credit model / template |")
    print("|---|---|---|---|---|---|")
    def get(mode):
        lab = {}
        for i, k in L.KEY.items():
            m = mode.split(":")[0]
            p = RUNS / "judge" / JID / m / k["gen_file"]
            if not p.exists():
                continue
            d = json.loads(p.read_text())
            if k["kind"] not in d:
                continue
            field = "target" if mode.endswith(":target") else "ref_cands"
            lab[i] = int(k["cand_i"] in d[k["kind"]][field][k["ref_i"]])
        return lab

    modes = (("Kimi K3.1 Pro, one call (strict_v2)", "strict_v2"), ("Kimi K3.1 Pro, two calls (twostep)", "twostep"),
             ("Kimi K3.1 Pro, step 1 only (target)", "twostep:target"))
    labs = {m: get(m) for _, m in modes}
    common = set.intersection(*(set(v) for v in labs.values()))
    for name, mode in modes + tuple((n + ", common pairs", m) for n, m in modes):
        lab = labs[mode] if not name.endswith("common pairs") else {i: v for i, v in labs[mode].items() if i in common}
        cells, oc, uc = [], [], []
        for src in ("all", "model", "template"):
            ids = [i for i in lab if src == "all" or L.SRC[i] == src]
            cells.append(L.fmt([lab[i] for i in ids], [ref[i]["same_mechanism_and_target"] for i in ids]))
            if src != "all":
                neg = [i for i in ids if ref[i]["same_mechanism_and_target"] == 0]
                pos = [i for i in ids if ref[i]["same_mechanism_and_target"] == 1]
                oc.append(f"{sum(lab[i] for i in neg)}/{len(neg)}")
                uc.append(f"{sum(1 - lab[i] for i in pos)}/{len(pos)}")
        print(f"| {name} | {cells[0]} | {cells[1]} | {cells[2]} | {' / '.join(oc)} | {' / '.join(uc)} |")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["judge", "report"])
    ap.add_argument("--workers", type=int, default=2)
    a = ap.parse_args()
    {"judge": cmd_judge, "report": cmd_report}[a.cmd](a)
