"""Human labels vs each other and vs the judges, on the 120-pair reference set (runs/labels/LABEL_RULE.md).

  python3 src/label_report.py

Annotators: Samrudh and Pranav, both on all 120 pairs. Pranav's labels come from two pages
(61 pairs from his first pages, 59 from label_tool_strict_v2_rest59.html); all 120 are used.
Reference labels: the adjudication page's export in label_out/ (any file name; found by its mode);
otherwise a provisional reference made of the pairs where both humans agree.
Judge labels are read from the current judge files, not from the key snapshot.
"""
import json
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from run import RUNS  # noqa: E402

LAB = RUNS / "labels"
OUT = LAB / "label_out"
JUDGES = {"primary GPT-5.4 mini": "droid__gpt-5.4-mini__r-low",
          "Kimi K3.1 Pro": "nvidia__moonshotai__kimi-k3.1-pro__nothink",
          "direct-API GPT-5.4 mini": "kaggle__openai__gpt-5.4-mini-2026-03-17__r-low"}
RULES = {"strict": ("strict_v2", "same_mechanism_and_target"), "lenient": ("lenient", "same_broad_concern")}


def labels(name):
    d = json.loads((OUT / name).read_text())
    return {r["pair_id"]: r for r in d["labels"] if r.get("same_mechanism_and_target") is not None}


KEY = {r["pair_id"]: r for r in map(json.loads, open(LAB / "key_strict_v2_human120.jsonl"))}
SAM = labels("labels_human120_samrudh.json")
CLEAN59 = labels("Threat Pair Labelling v2 (3).json")
FAST = {**labels("Threat Pair Labelling v2.json"), **labels("Threat Pair Labelling v2 (1).json")}
FAST61 = {i: r for i, r in FAST.items() if i in SAM and i not in CLEAN59}
PRANAV_ALL = {**FAST61, **CLEAN59}
assert set(SAM) == set(KEY) and len(CLEAN59) == 59 and len(FAST61) == 61 and set(PRANAV_ALL) == set(SAM)
SRC = {i: ("template" if "/template/" in k["gen_file"] else "model") for i, k in KEY.items()}
ADJ_FILES = sorted((f for f in OUT.glob("*.json") if json.loads(f.read_text()).get("mode") == "strict_v2_adjudicate"),
                   key=lambda f: f.stat().st_mtime)
ADJ = None
if ADJ_FILES:  # adjudication page export: the disagreement pairs; agreed pairs keep the shared label
    _dec = labels(ADJ_FILES[-1].name)
    ADJ = {i: (_dec[i] if i in _dec else SAM[i]) for i in SAM
           if i in _dec or all(SAM[i][f] == PRANAV_ALL[i][f] for _, f in RULES.values())}
    assert len(ADJ) == 120, f"adjudication incomplete: {len(ADJ)}/120"


def judge_label(jid, mode, k):
    p = RUNS / "judge" / jid / mode / k["gen_file"]
    if not p.exists():
        return None
    d = json.loads(p.read_text())
    if k["kind"] not in d:
        return None
    return int(k["cand_i"] in d[k["kind"]]["ref_cands"][k["ref_i"]])


def kappa(a, b):
    n = len(a)
    if n == 0:
        return float("nan")
    po = sum(x == y for x, y in zip(a, b)) / n
    pa, pb = sum(a) / n, sum(b) / n
    pe = pa * pb + (1 - pa) * (1 - pb)
    return (po - pe) / (1 - pe) if pe < 1 else float("nan")


def kci(a, b, reps=4000, seed=0):
    a, b = map(list, zip(*sorted(zip(a, b)))) if a else (a, b)  # CI depends only on the pairs, not their order
    r, n, ks = random.Random(seed), len(a), []
    for _ in range(reps):
        idx = [r.randrange(n) for _ in range(n)]
        k = kappa([a[i] for i in idx], [b[i] for i in idx])
        if k == k:
            ks.append(k)
    ks.sort()
    return kappa(a, b), ks[int(0.025 * len(ks))], ks[int(0.975 * len(ks)) - 1]


def fmt(a, b):
    if len(a) < 2:
        return f"n={len(a)}"
    k, lo, hi = kci(a, b)
    return f"{k:.2f} [{lo:.2f}, {hi:.2f}] n={len(a)}"


def pairs(X, Y, field, ids):
    c = [i for i in sorted(ids) if i in X and i in Y]
    return [X[i][field] for i in c], [Y[i][field] for i in c]


print("# Human labels\n")
print("## Agreement between the two humans (Cohen's kappa [bootstrap 95% CI])\n")
print("| Pranav batch | Pairs | Strict | Lenient |")
print("|---|---|---|---|")
for nm, P in (("all 120", PRANAV_ALL), ("59-pair page", CLEAN59), ("first 61", FAST61)):
    for src in ("all", "model", "template"):
        ids = [i for i in P if src == "all" or SRC[i] == src]
        row = [fmt(*pairs(SAM, P, f, ids)) for _, f in RULES.values()]
        print(f"| {nm} | {src} | {row[0]} | {row[1]} |")
for nm, P in (("all 120", PRANAV_ALL), ("59-pair page", CLEAN59), ("first 61", FAST61)):
    print(f"\nBase rates on {nm}: " + "; ".join(
        f"{r}: Samrudh {sum(SAM[i][f] for i in P) / len(P):.2f}, Pranav {sum(P[i][f] for i in P) / len(P):.2f}"
        for r, (_, f) in RULES.items()))


def reference(P):
    """Adjudicated labels if they exist, else the pairs where both humans agree on that rule."""
    if ADJ is not None:
        return ADJ, "adjudicated"
    return {i: SAM[i] for i in P}, "agreed-only"


def judge_table(title, ref_ids_by_rule, ref):
    print(f"\n## {title}\n")
    print("| Judge | Rule | All | Model pairs | Template pairs | over-credit (judge yes, ref no) model / template | under-credit model / template |")
    print("|---|---|---|---|---|---|---|")
    for jn, jid in JUDGES.items():
        for rule, (mode, field) in RULES.items():
            J = {i: judge_label(jid, mode, KEY[i]) for i in ref_ids_by_rule[rule]}
            J = {i: v for i, v in J.items() if v is not None}
            cells, oc, uc = [], [], []
            for src in ("all", "model", "template"):
                ids = [i for i in J if src == "all" or SRC[i] == src]
                a, b = [J[i] for i in ids], [ref[i][field] for i in ids]
                cells.append(fmt(a, b))
                if src != "all":
                    neg = [i for i in ids if ref[i][field] == 0]
                    pos = [i for i in ids if ref[i][field] == 1]
                    oc.append(f"{sum(J[i] for i in neg)}/{len(neg)}" if neg else "-")
                    uc.append(f"{sum(1 - J[i] for i in pos)}/{len(pos)}" if pos else "-")
            print(f"| {jn} | {rule} | {cells[0]} | {cells[1]} | {cells[2]} | {' / '.join(oc)} | {' / '.join(uc)} |")


print("\n# Judges\n")
if ADJ is not None:
    ids = {r: set(ADJ) for r in RULES}
    judge_table("Judge vs adjudicated labels (the decision rule applies here)", ids, ADJ)
else:
    print("No adjudicated.json yet: the decision-rule numbers are not available. Provisional tables follow.")
    for nm, P in (("all 120", PRANAV_ALL), ("59-pair page", CLEAN59)):
        ids = {r: {i for i in P if SAM[i][f] == P[i][f]} for r, (_, f) in RULES.items()}
        judge_table(f"Provisional: judge vs pairs where both humans agree ({nm}; strict n={len(ids['strict'])}, "
                    f"lenient n={len(ids['lenient'])})", ids, SAM)
judge_table("Single annotator: judge vs Samrudh, all 120 (as in LABEL_RULE.md)", {r: set(SAM) for r in RULES}, SAM)
judge_table("Single annotator: judge vs Pranav, all 120", {r: set(PRANAV_ALL) for r in RULES}, PRANAV_ALL)

dis = sorted(i for i in SAM if any(SAM[i][f] != PRANAV_ALL[i][f] for _, f in RULES.values()))
print(f"\nPairs needing adjudication (either rule, all 120): {len(dis)} "
      f"({sum(i in CLEAN59 for i in dis)} from the 59-pair page, {sum(i in FAST61 for i in dis)} from the first 61)")

if ADJ is not None:
    print("\n## Strict errors by pair kind (judge vs adjudicated): own pairs inflate or deflate own coverage, "
          "random/nearest pairs the swap score\n")
    print("| Judge | Source | Kind | over-credit | under-credit |")
    print("|---|---|---|---|---|")
    mode, field = RULES["strict"]
    for jn, jid in JUDGES.items():
        for src in ("model", "template"):
            for kind in ("own", "random", "nearest"):
                ids = [i for i in ADJ if SRC[i] == src and KEY[i]["kind"] == kind]
                J = {i: judge_label(jid, mode, KEY[i]) for i in ids}
                J = {i: v for i, v in J.items() if v is not None}
                if not J:
                    continue
                neg = [i for i in J if ADJ[i][field] == 0]
                pos = [i for i in J if ADJ[i][field] == 1]
                print(f"| {jn} | {src} | {kind} | {sum(J[i] for i in neg)}/{len(neg)} | {sum(1 - J[i] for i in pos)}/{len(pos)} |")
    print("\nHuman-vs-adjudicated (each annotator vs the adjudicated labels), strict / lenient:")
    for nm, H in (("Samrudh", SAM), ("Pranav", PRANAV_ALL)):
        print(f"  {nm}: " + "; ".join(fmt(*pairs(H, ADJ, f, ADJ)) for _, f in RULES.values()))
