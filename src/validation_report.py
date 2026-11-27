"""Judge validation summary (Section 3.3 and Appendix "Judge validation details").

  python3 src/validation_report.py

For every judge configuration under runs/validate/judged/<judge>/<mode>/<writer>/, the rate at which each
item kind is matched to the reference it was written from: paraphrases should be matched (target >= 0.9);
same-attack and same-component decoys should not (target <= 0.1 under the strict rule).
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from run import RUNS  # noqa: E402

V = RUNS.parent / "runs" / "validate" / "judged" if not (RUNS / "validate").exists() else RUNS / "validate" / "judged"
print("| Judge | Rule | Writer | Systems | Paraphrase | Same-attack decoy | Same-component decoy |")
print("|---|---|---|---|---|---|---|")
for jd in sorted(V.iterdir()):
    for md in sorted(jd.iterdir()):
        for wd in sorted(md.iterdir()):
            tally, n_sys = {}, 0
            for p in sorted(wd.glob("*.json")):
                d = json.loads(p.read_text())
                n_sys += 1
                for ci, it in enumerate(d["items"]):
                    t = tally.setdefault(it["kind"], [0, 0])
                    t[0] += ci in d["ref_cands"][it["ref"]]
                    t[1] += 1
            r = {k: f"{h / n:.2f} (n={n})" for k, (h, n) in tally.items()}
            print(f"| {jd.name} | {md.name} | {wd.name} | {n_sys} | {r.get('paraphrase', '')} | "
                  f"{r.get('same_attack', '')} | {r.get('same_component', '')} |")
