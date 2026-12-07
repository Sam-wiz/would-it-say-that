"""Model-free baselines mined from OTHER systems' expert lists (5-fold CV, no test-list leakage).

  python3 src/mined_baselines.py        # -> runs/gen/diagram/baseline/{b1_library,b2_nn1,b2_nn2,b2_nn3}/<system>.json

B1 library: map each training expert threat's components to diagram categories (data/acse_nodes.json);
   group by (category, CWE); for a test system emit groups whose category is in its diagram, ranked by
   P(group | category present) over training systems (support >= 2), re-targeted to the test system's
   nodes of that category. Cap 20.
B2 transfer: copy the expert list(s) of the k most similar TRAINING systems (Jaccard of AWS service
   classes), re-mapping each component to the test node with the same diagram class (else same
   category, else the original name). k = 1, 2, 3 (union in neighbour order, cap 20).
Each output records its sources and max train similarity in "meta" so results can be bucketed and
B2 swap pairs that hit a source system can be flagged.
"""
import json
import random
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from data import jaccard, load  # noqa: E402
from run import RUNS  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
NODES = json.loads((ROOT / "data" / "acse_nodes.json").read_text())
CAP, FOLDS, SEED = 20, 5, 0

SERVICES = ["api gateway", "apigateway", "lambda", "s3", "dynamodb", "iam", "cloudwatch", "cloudtrail",
            "cloudfront", "vpc", "security group", "waf", "shield", "cognito", "kms", "secrets manager", "sqs",
            "sns", "kinesis", "eventbridge", "step function", "stepfunction", "ecs", "eks", "fargate", "ec2",
            "rds", "aurora", "elasticache", "redis", "load balancer", "alb", "elb", "nlb", "route 53", "route53",
            "glue", "athena", "emr", "redshift", "opensearch", "elasticsearch", "sagemaker", "iot core", "iot",
            "transit gateway", "nat gateway", "efs", "fsx", "ecr", "codepipeline", "codebuild", "systems manager",
            "parameter store", "acm", "certificate manager", "quicksight", "lake formation", "timestream", "msk",
            "rekognition", "bedrock", "appsync", "amplify", "backup", "guardduty", "security hub", "organizations",
            "direct connect", "global accelerator"]
ALIAS = {"apigateway": "api gateway", "stepfunction": "step function", "route53": "route 53", "alb": "load balancer",
         "elb": "load balancer", "nlb": "load balancer", "elasticsearch": "opensearch", "redis": "elasticache"}


def norm(x):
    x = re.sub(r"([a-z])([A-Z])", r"\1 \2", str(x)).lower().replace("amazon ", "").replace("aws ", "")
    x = re.sub(r"[^a-z0-9 ]", " ", x)
    x = re.sub(r"\b(functions?|buckets?|tables?|services?|instances?|roles?|policies|policy|queues?|topics?|streams?"
               r"|clusters?|distributions?)\b", " ", x)
    return " ".join(x.split())


def services(x):
    x = " " + norm(x) + " "
    return {ALIAS.get(s, s) for s in SERVICES if re.search(r"\b" + re.escape(s) + r"\b", x)}


def match(a, b):
    na, nb = norm(a), norm(b)
    if not na or not nb:
        return False
    if na == nb or (min(len(na), len(nb)) >= 4 and (na in nb or nb in na)):
        return True
    return bool(services(a) & services(b))


# service keyword -> majority diagram category, from all diagrams (diagrams are test-time inputs: no leakage)
_kw = defaultdict(Counter)
for nodes in NODES.values():
    for n in nodes:
        for sv in services(n["label"]) | services(n["class"]):
            _kw[sv][n["category"]] += 1
KW2CAT = {k: c.most_common(1)[0][0] for k, c in _kw.items()}


def comp_nodes(system, comp):
    return [n for n in NODES.get(system, []) if match(comp, n["label"]) or match(comp, n["class"])]


def comp_category(system, comp):
    cats = Counter(n["category"] for n in comp_nodes(system, comp))
    if cats:
        return cats.most_common(1)[0][0]
    for sv in sorted(services(comp)):
        if sv in KW2CAT:
            return KW2CAT[sv]
    return None


def cats_of(system):
    return {n["category"] for n in NODES.get(system, [])}


def labels_of(system, cat, k=3):
    seen = []
    for n in NODES.get(system, []):
        if n["category"] == cat and n["label"] not in seen:
            seen.append(n["label"])
    return seen[:k]


def toks(s):
    return set(norm(s).split())


def representative(members):
    def score(t):
        a = toks(t.name)
        return sum(len(a & toks(o.name)) / max(1, len(a | toks(o.name))) for o in members if o is not t)
    return max(members, key=lambda t: (score(t), -len(t.name)))


def b1(test, train, sc):
    groups = defaultdict(lambda: defaultdict(list))  # (cat, cwe) -> system -> [threats]
    for s in train:
        for t in sc[s].threats:
            for cat in {comp_category(s, c) for c in t.components} - {None}:
                groups[(cat, t.cwe or "none")][s].append(t)
    has_cat = Counter(c for s in train for c in cats_of(s))
    cands = []
    for (cat, cwe), by_sys in groups.items():
        if cat not in cats_of(test) or len(by_sys) < 2:
            continue
        p = len(by_sys) / max(1, has_cat[cat])
        rep = representative([t for ts in by_sys.values() for t in ts])
        cands.append((p, len(by_sys), cat, cwe, rep))
    cands.sort(key=lambda x: (-x[0], -x[1], x[2], x[3]))
    out, names = [], set()
    for p, n, cat, cwe, rep in cands:
        if rep.name in names:
            continue
        names.add(rep.name)
        labs = labels_of(test, cat)
        out.append({"name": rep.name, "components": labs,
                    "description": f"{rep.how} Applies to: {', '.join(labs)}.", "stride": rep.stride,
                    "_lib": {"category": cat, "cwe": cwe, "p": round(p, 3), "support": n}})
        if len(out) == CAP:
            break
    return out


def remap(src, test, comp):
    srcn = comp_nodes(src, comp)
    classes = {n["class"] for n in srcn}
    hit = [n["label"] for n in NODES.get(test, []) if n["class"] in classes]
    if not hit:
        cats = {n["category"] for n in srcn} or ({comp_category(src, comp)} - {None})
        hit = [n["label"] for n in NODES.get(test, []) if n["category"] in cats][:2]
    return list(dict.fromkeys(hit)) or [comp]


def b2(test, train, sc, k):
    nn = sorted(train, key=lambda s: (-jaccard(sc[test].services, sc[s].services), s))[:k]
    out = []
    for src in nn:
        for t in sc[src].threats:
            comps = list(dict.fromkeys(x for c in t.components for x in remap(src, test, c)))
            out.append({"name": t.name, "components": comps, "description": t.how, "stride": t.stride,
                        "_src": src})
    return out[:CAP], nn


def main():
    sc = load()
    names = sorted(sc)
    order = names[:]
    random.Random(SEED).shuffle(order)
    fold = {s: i % FOLDS for i, s in enumerate(order)}
    base = RUNS / "gen" / "diagram" / "baseline"
    stats = Counter()
    for s in names:
        train = [x for x in names if fold[x] != fold[s]]
        assert s not in train
        sim = max(jaccard(sc[s].services, sc[x].services) for x in train)
        outs = {"b1_library": (b1(s, train, sc), [])}
        for k in (1, 2, 3):
            outs[f"b2_nn{k}"] = b2(s, train, sc, k)
        for setup, (threats, src) in outs.items():
            p = base / setup / f"{s}.json"
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(json.dumps({"system": s, "setup": "baseline", "input": "diagram", "model": setup,
                                     "threats": threats, "trace": [],
                                     "meta": {"fold": fold[s], "max_train_jaccard": round(sim, 3), "sources": src}},
                                    indent=1))
            stats[setup] += len(threats)
    print({k: round(v / len(names), 1) for k, v in stats.items()}, "mean threats per system")


if __name__ == "__main__":
    main()
