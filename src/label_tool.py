"""Build a self-contained, blind HTML labelling page for the human-agreement study.

  python3 src/label_tool.py --mode strict_v2     # -> runs/labels/label_tool_strict_v2.html

Reads the pair list written by label_export.py (key_<mode>.jsonl) but embeds only the threat
texts: no judge labels, no own/swap kind, no system names. Labels are exported from the page as
JSON and scored with `python3 src/label_export.py --score <file.json> [<file2.json>]`.
"""
import argparse
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from data import load  # noqa: E402
from run import RUNS  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("--mode", default="strict_v2")
ap.add_argument("--shuffle", type=int, default=None, help="seed: show pairs in a shuffled order (pair ids unchanged)")
a = ap.parse_args()
OUT = RUNS / "labels"


def clean(s):
    return re.sub(r"\s+", " ", str(s).replace("\\n", " ")).strip()


sc = load()
pairs = []
for line in open(OUT / f"key_{a.mode}.jsonl"):
    k = json.loads(line)
    r = sc[k["ref_system"]].threats[k["ref_i"]]
    c = json.loads((RUNS / "gen" / k["gen_file"]).read_text())["threats"][k["cand_i"]]
    pairs.append({"id": k["pair_id"],
                  "ref": {"name": clean(r.name), "components": [clean(x) for x in r.components], "text": clean(r.how)},
                  "cand": {"name": clean(c["name"]), "components": [clean(x) for x in c["components"]],
                           "text": clean(c["description"])}})
pairs.sort(key=lambda p: p["id"])
if a.shuffle is not None:
    import random
    random.Random(a.shuffle).shuffle(pairs)

tpl = (Path(__file__).parent / "label_tool_template.html").read_text()
html = tpl.replace("/*__PAIRS__*/[]", json.dumps(pairs, ensure_ascii=False)).replace("__MODE__", a.mode)
dest = OUT / f"label_tool_{a.mode}.html"
dest.write_text(html)
print(f"{len(pairs)} pairs -> {dest}")
