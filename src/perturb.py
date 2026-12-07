"""Perturbation test: do a model's threats follow a change to the architecture?

  python3 src/perturb.py build                         # perturbed diagrams for the 20 pilot systems -> data/perturb/
  python3 src/perturb.py gen --model codex:gpt-6.1-sol --workers 2
  python3 src/perturb.py report --model codex:gpt-6.1-sol > out/perturb.md

Two perturbations per system, both deterministic and made without looking at expert lists:
  drop  remove the non-actor component that the model's original output names most often (ties: more edges,
        then name; its label must be unique in the diagram), with every edge statement and comment/docstring line that mentions it;
  add   add one new component, a "Partner SFTP Server" (AWS Transfer Family), feeding the diagram's first
        data store, so an extra ingestion path exists that the original does not have.
Generation is the paper's single prompt with the perturbed diagram, same wrapper as the original row.
Scoring is string matching on the component's label (no judge): share of threats naming it, and whether
any threat names it, original vs perturbed. The rest of the list is compared by the overlap of the
component labels it names.
"""
import argparse
import dataclasses
import json
import re
import statistics as st
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import generate as G  # noqa: E402
from data import ROOT, load  # noqa: E402
from llm import Router  # noqa: E402
from run import RUNS, pmap, slug, systems  # noqa: E402

PDIR = ROOT / "data" / "perturb"
NODE = re.compile(r"(\b[A-Za-z_]\w*)\s*=\s*([A-Z]\w*)\(\s*(['\"])(.*?)\3", re.S)
ACTOR = {"Users", "User", "Client", "Mobile", "Internet", "Users"}
STORE = re.compile(r"Dynamodb|RDS|Aurora|S3|Redshift|Neptune|DocumentDB|Timestream|EFS|FSx|Database|Opensearch|"
                   r"ElastiCache|Elasticache", re.I)
ADD_LABEL = "Partner SFTP Server"


def norm(label):
    return re.sub(r"\s+", " ", label.replace("\\n", " ").replace("\n", " ")).strip()


def nodes(diagram):
    return {v: (norm(lab), cls) for v, cls, _, lab in NODE.findall(diagram) if cls not in ("Diagram", "Cluster", "Edge")}


def mentions(threat, label):
    text = " ".join([threat.get("name", ""), " ".join(threat.get("components", [])), threat.get("description", "")])
    return label.lower() in norm(text).lower()


def statements(diagram):
    out, buf, depth = [], [], 0
    for line in diagram.splitlines(keepends=True):
        buf.append(line)
        code = re.sub(r"#.*$", "", line)
        depth += code.count("(") + code.count("[") - code.count(")") - code.count("]")
        if depth <= 0:
            out.append("".join(buf))
            buf, depth = [], 0
    if buf:
        out.append("".join(buf))
    return out


def drop(diagram, var, label):
    kept = []
    tok = re.compile(rf"\b{re.escape(var)}\b")
    for stmt in statements(diagram):
        code = re.sub(r"#.*$", "", stmt, flags=re.M)
        if tok.search(code):
            if re.match(rf"\s*{re.escape(var)}\s*=", code) or ">>" in code or "<<" in code or " - " in code:
                continue  # its own definition or an edge that uses it
            stmt = re.sub(rf",\s*{re.escape(var)}\b|\b{re.escape(var)}\s*,\s*", "", stmt)  # list member
        kept.append(stmt)
    text = "".join(kept)
    words = [w for w in re.split(r"\W+", label) if len(w) > 2]
    lines = []
    for line in text.splitlines(keepends=True):  # comments and docstring lines naming the component
        is_code = not line.lstrip().startswith("#") and NODE.search(line) or ">>" in line
        if not is_code and label.lower() in norm(line).lower():
            continue
        lines.append(line)
    return "".join(lines)


def add(diagram):
    ns = nodes(diagram)
    store = next((v for v, (lab, cls) in ns.items() if STORE.search(cls)), None)
    m = list(re.finditer(r"^(\s*)\w+\s*=\s*[A-Z]\w*\(", diagram, re.M))
    last = m[-1]
    ind = last.group(1)
    end = diagram.index("\n", last.start())
    stmts = statements(diagram[last.start():])
    end = last.start() + len(stmts[0])
    new = (f"{ind}partner_sftp = TransferForSftp(\"{ADD_LABEL}\")\n"
           + (f"{ind}partner_sftp >> Edge(label=\"partner file uploads\") >> {store}\n" if store else ""))
    head = "from diagrams.aws.migration import TransferForSftp\n"
    return head + diagram[:end] + new + diagram[end:], store


def cmd_build(a):
    sc = load()
    PDIR.mkdir(parents=True, exist_ok=True)
    for s in systems(20):
        d = sc[s].diagram
        ns = nodes(d)
        orig = json.loads((RUNS / "gen" / "diagram" / "single" / slug(a.model) / f"{s}.json").read_text())["threats"]
        deg = {v: len(re.findall(rf"\b{re.escape(v)}\b", d)) for v in ns}
        cand = [(sum(mentions(t, lab) for t in orig), deg[v], v) for v, (lab, cls) in ns.items()
                if cls not in ACTOR and len(lab) > 3
                and sum(l.lower() == lab.lower() for l, _ in ns.values()) == 1]  # label unique in the diagram
        cnt, _, var = max(cand)
        dropped = drop(d, var, ns[var][0])
        added, store = add(d)
        (PDIR / f"{s}.json").write_text(json.dumps({
            "system": s, "drop_var": var, "drop_label": ns[var][0], "orig_mentions": cnt,
            "drop_label_left_in_diagram": ns[var][0].lower() in norm(dropped).lower(),
            "add_label": ADD_LABEL, "add_feeds": store, "drop": dropped, "add": added}, indent=1))
        print(f"[build] {s}: drop {ns[var][0]!r} ({cnt} orig threats name it; "
              f"{len(d) - len(dropped)} chars removed; label left: {ns[var][0].lower() in norm(dropped).lower()}); "
              f"add feeds {store}")


def cmd_gen(a):
    client, sc = Router(), load()
    jobs = [(s, kind) for s in systems(20) for kind in ("drop", "add")]

    def one(job):
        s, kind = job
        out = RUNS / "gen" / f"perturb_{kind}" / "single" / slug(a.model) / f"{s}.json"
        if out.exists():
            return
        spec = json.loads((PDIR / f"{s}.json").read_text())
        scn = dataclasses.replace(sc[s], diagram=spec[kind])
        g = G.Gen(client, a.model)
        threats = G.single(g, scn, "diagram")
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps({"system": s, "setup": "single", "input": f"perturb_{kind}", "model": a.model,
                                   "threats": threats, "trace": g.trace}, indent=1))
        print(f"[gen] {kind}/{s}: {len(threats)} threats", flush=True)

    pmap(one, jobs, a.workers)


def cmd_report(a):
    S = systems(20)
    rows = []
    for s in S:
        spec = json.loads((PDIR / f"{s}.json").read_text())
        load_t = lambda inp: json.loads((RUNS / "gen" / inp / "single" / slug(a.model) / f"{s}.json").read_text())["threats"]
        try:
            o, d, ad = load_t("diagram"), load_t("perturb_drop"), load_t("perturb_add")
        except FileNotFoundError:
            continue
        lab, new = spec["drop_label"], spec["add_label"]
        share = lambda ts, l: sum(mentions(t, l) for t in ts) / len(ts) if ts else 0
        rows.append({"s": s, "lab": lab, "o_drop": share(o, lab), "d_drop": share(d, lab),
                     "o_any": any(mentions(t, lab) for t in o), "d_any": any(mentions(t, lab) for t in d),
                     "o_new": share(o, new), "a_new": share(ad, new), "a_any": any(mentions(t, new) for t in ad),
                     "n": (len(o), len(d), len(ad))})
    n = len(rows)
    print(f"## Perturbation test, {a.model}, {n} pilot systems\n")
    print(f"- **Drop.** Threats naming the removed component: {st.mean(r['o_drop'] for r in rows):.3f} of the "
          f"original list vs {st.mean(r['d_drop'] for r in rows):.3f} after removal; systems with any such threat "
          f"{sum(r['o_any'] for r in rows)}/{n} vs {sum(r['d_any'] for r in rows)}/{n}.")
    print(f"- **Add.** Threats naming the added {ADD_LABEL}: {st.mean(r['o_new'] for r in rows):.3f} originally vs "
          f"{st.mean(r['a_new'] for r in rows):.3f} after adding it; systems with any {sum(r['a_any'] for r in rows)}/{n}.")
    print(f"- List lengths (orig / drop / add): {st.mean(r['n'][0] for r in rows):.1f} / "
          f"{st.mean(r['n'][1] for r in rows):.1f} / {st.mean(r['n'][2] for r in rows):.1f}\n")
    print("| System | removed component | share orig -> drop | added share |\n|---|---|---|---|")
    for r in rows:
        print(f"| {r['s']} | {r['lab']} | {r['o_drop']:.2f} -> {r['d_drop']:.2f} | {r['a_new']:.2f} |")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["build", "gen", "report"])
    ap.add_argument("--model", default="codex:gpt-6.1-sol")
    ap.add_argument("--workers", type=int, default=2)
    a = ap.parse_args()
    {"build": cmd_build, "gen": cmd_gen, "report": cmd_report}[a.cmd](a)
