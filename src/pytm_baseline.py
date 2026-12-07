"""Rule-based tool baseline: OWASP pytm run on each ACSE-Eval diagram, no model.

  .venv-pytm/bin/python src/pytm_baseline.py            # pytm 1.4.1 in a Python 3.12 venv (uv pip install pytm)

The diagrams-as-code file is parsed, not executed: each `var = Class("label")` node becomes a pytm element by
the node's diagrams module (compute -> Lambda/Process, database/storage/analytics stores -> Datastore,
network edge -> Server, users/clients -> Actor, everything else -> Process), each `a >> b` edge a Dataflow, and
each `with Cluster("X"):` block a Boundary. Elements keep pytm's default attributes, since the diagram says
nothing about encryption, authentication or input handling; pytm's rule library then decides which of its
114 threats apply. Findings are de-duplicated by (threat, element), ordered by pytm severity, taken
round-robin over elements in diagram order and capped at 20, like the component templates.
Output: runs/gen/diagram/tool/pytm/<system>.json.
"""
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from data import load  # noqa: E402
from run import RUNS  # noqa: E402

import pytm  # noqa: E402
from pytm import TM, Actor, Boundary, Dataflow, Datastore, Lambda, Process, Server  # noqa: E402

NODE = re.compile(r"(\b[A-Za-z_]\w*)\s*=\s*([A-Z]\w*)\(\s*(['\"])(.*?)\3", re.S)
IMPORT = re.compile(r"^from\s+diagrams\.([\w.]+)\s+import\s+(.+)$", re.M)
CLUSTER = re.compile(r"^(\s*)with\s+Cluster\(\s*(['\"])(.*?)\2")
SEV = {"very high": 0, "high": 1, "medium": 2, "low": 3, "very low": 4, "info": 5}
STORE = re.compile(r"Dynamodb|RDS|Aurora|S3|Storage|Elasticache|ElastiCache|Redshift|Neptune|DocumentDB|Timestream|"
                   r"EFS|FSx|Backup|Glacier|Database|Keyspaces|Opensearch|ElasticsearchService|LakeFormation|"
                   r"Datastore|Cache|Bucket|Kinesis|Firehose|SQS|Queue|Stream", re.I)


def kind(module, cls):
    if module.startswith("onprem.client") or module.startswith("generic.device") or cls in ("Users", "User", "Client", "Mobile", "Internet"):
        return Actor
    if cls == "Lambda":
        return Lambda
    if STORE.search(cls) or ".database" in module or ".storage" in module:
        return Datastore
    if ".network" in module:
        return Server
    return Process


def parse(diagram):
    mod = {}
    for m, names in IMPORT.findall(diagram):
        for n in re.split(r"[,\s()]+", names):
            if n:
                mod[n] = m
    nodes, boundary, stack = {}, {}, []
    for line in diagram.splitlines():
        ind = len(line) - len(line.lstrip())
        while stack and ind <= stack[-1][0] and line.strip():
            stack.pop()
        c = CLUSTER.match(line)
        if c:
            stack.append((len(c.group(1)), c.group(3).replace("\n", " ")))
            continue
        for var, cls, _, label in NODE.findall(line):
            if cls in ("Diagram", "Cluster", "Edge"):
                continue
            nodes[var] = (label.replace("\\n", " ").replace("\n", " ").strip(), mod.get(cls, ""), cls)
            boundary[var] = stack[-1][1] if stack else None
    edges = []
    stmts, buf, depth = [], "", 0  # join lines while brackets are open, so multi-line edges stay whole
    for line in diagram.splitlines():
        line = re.sub(r"#.*$", "", line)
        buf += " " + line
        depth += line.count("(") + line.count("[") - line.count(")") - line.count("]")
        if depth <= 0 and not buf.rstrip().endswith("\\"):
            stmts.append(buf)
            buf, depth = "", 0
    for stmt in stmts:
        if ">>" not in stmt and "<<" not in stmt:
            continue
        stmt = re.sub(r"Edge\((?:[^()]|\([^()]*\))*\)", "", stmt)
        for op in (">>", "<<"):
            parts = [p.strip() for p in stmt.split(op)]
            if len(parts) < 2:
                continue
            groups = [[v for v in re.findall(r"\b[A-Za-z_]\w*\b", p) if v in nodes] for p in parts]
            groups = [g for g in groups if g]  # an Edge(...) between two >> leaves an empty part
            for a, b in zip(groups, groups[1:]):
                for x in a:
                    for y in b:
                        if x != y:
                            edges.append((x, y) if op == ">>" else (y, x))
    return nodes, boundary, list(dict.fromkeys(edges))


def run_pytm(name, nodes, boundary, edges):
    TM.reset()
    tm = TM(name)
    tm.description = name
    bounds = {b: Boundary(b) for b in set(boundary.values()) if b}
    el = {}
    for var, (label, module, cls) in nodes.items():
        e = kind(module, cls)(label)
        if boundary.get(var):
            e.inBoundary = bounds[boundary[var]]
        el[var] = e
    for i, (a, b) in enumerate(edges):
        Dataflow(el[a], el[b], f"{nodes[a][0]} to {nodes[b][0]}")
    tm.resolve()
    order = {e.name: i for i, e in enumerate(el.values())}
    out = []
    for f in tm.findings:
        tgt = f.element
        comps = [tgt.source.name, tgt.sink.name] if isinstance(tgt, Dataflow) else [tgt.name]
        out.append({"sid": f.threat_id, "name": f"{f.description} ({tgt.name})", "components": comps,
                    "description": re.sub(r"\s+", " ", f.details or f.description).strip()[:400],
                    "severity": f.severity, "pos": min(order.get(c, 999) for c in comps)})
    return out


def cap(findings, k=20):
    seen, by_el = set(), {}
    for f in sorted(findings, key=lambda f: (SEV.get(str(f["severity"]).lower(), 6), f["sid"])):
        key = (f["sid"], tuple(f["components"]))
        if key not in seen:
            seen.add(key)
            by_el.setdefault((f["pos"], tuple(f["components"])), []).append(f)
    queues = [by_el[k] for k in sorted(by_el)]
    picked, i = [], 0
    while len(picked) < k and any(i < len(q) for q in queues):
        for q in queues:
            if i < len(q) and len(picked) < k:
                picked.append(q[i])
        i += 1
    return [{"name": f["name"], "components": f["components"], "description": f["description"], "stride": []}
            for f in picked]


def main():
    sc = load()
    stats = []
    for s in sorted(sc):
        nodes, boundary, edges = parse(sc[s].diagram)
        findings = run_pytm(s, nodes, boundary, edges) if nodes else []
        threats = cap(findings)
        out = RUNS / "gen" / "diagram" / "tool" / "pytm" / f"{s}.json"
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps({"system": s, "setup": "tool", "input": "diagram", "model": "pytm",
                                   "pytm_version": pytm.__version__ if hasattr(pytm, "__version__") else "1.4.1",
                                   "n_nodes": len(nodes), "n_edges": len(edges), "n_findings": len(findings),
                                   "threats": threats, "trace": []}, indent=1))
        stats.append((len(nodes), len(edges), len(findings), len(threats)))
    n = len(stats)
    print(f"{n} systems; mean nodes {sum(x[0] for x in stats) / n:.1f}, edges {sum(x[1] for x in stats) / n:.1f}, "
          f"raw findings {sum(x[2] for x in stats) / n:.1f}, kept {sum(x[3] for x in stats) / n:.1f}; "
          f"systems with no nodes {sum(x[0] == 0 for x in stats)}, no edges {sum(x[1] == 0 for x in stats)}")


if __name__ == "__main__":
    main()
