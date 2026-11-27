"""ACSE-Eval loader + swap partners.

Scenario = diagram.py (architecture-as-code), CDK source, expert threat list.
Swap partners: `random` (seeded derangement) and `nearest` (most similar other system by the
set of AWS services imported in diagram.py, i.e. the hardest mismatched reference list).
"""
from __future__ import annotations

import json
import os
import random
import re
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ACSE = ROOT / "data" / "acse-eval"
CNCF = ROOT / "data" / "cncf" / "systems"
DATASET = os.environ.get("TM_DATASET", "acse")  # acse | cncf
CDK_EXT = {".ts", ".py", ".js", ".graphql"}


@dataclass
class Threat:
    id: str
    name: str
    components: list[str]
    how: str
    stride: list[str]
    cwe: str = ""

    def text(self) -> str:
        comp = ", ".join(self.components)
        return f"{self.name} — components: {comp}. {self.how}"


@dataclass
class Scenario:
    name: str
    diagram: str
    cdk: str
    threats: list[Threat]
    services: frozenset[str] = field(default_factory=frozenset)

    def system_text(self, mode: str = "diagram") -> str:
        if not self.cdk and mode == "diagram" and self.diagram.lstrip().startswith("#"):
            return f"Architecture description (from the project's security self-assessment):\n\n{self.diagram}"
        if mode == "diagram":
            return f"Architecture (diagrams-as-code, Python):\n```python\n{self.diagram}\n```"
        if mode == "notitle":
            return f"Architecture (diagrams-as-code, Python):\n```python\n{_strip(self.diagram)}\n```"
        if mode == "anon":
            return f"Architecture (diagrams-as-code, Python):\n```python\n{anonymise(self.diagram)[0]}\n```"
        if mode == "full":
            return (f"Architecture (diagrams-as-code, Python):\n```python\n{self.diagram}\n```\n\n"
                    f"Infrastructure as code (AWS CDK):\n{self.cdk}")
        raise ValueError(mode)


def _cdk_text(d: Path, limit: int = 60_000) -> str:
    parts = []
    for p in sorted(d.rglob("*")):
        if p.is_file() and p.suffix in CDK_EXT and "node_modules" not in p.parts \
                and not p.name.endswith(".d.ts") and "test" not in p.parts:
            parts.append(f"// FILE: {p.relative_to(d)}\n{p.read_text(errors='replace')}")
    s = "\n\n".join(parts)
    return s if len(s) <= limit else s[:limit] + "\n// [truncated]"


def _services(diagram: str) -> frozenset[str]:
    out = set()
    pat = r"from\s+diagrams\.([\w.]+)\s+import\s+(\([^)]*\)|[^\n]+)"
    for mod, names in re.findall(pat, diagram):
        names = re.sub(r"#[^\n]*", "", names)
        for n in re.split(r"[,\s()]+", names):
            if n and n != "as":
                out.add(f"{mod}.{n}")
    return frozenset(out)


def _load_cncf() -> dict[str, Scenario]:
    out = {}
    for p in sorted(CNCF.glob("*.json")):
        d = json.loads(p.read_text())
        threats = [Threat(id=f"T{i + 1}", name=t.get("name", ""), components=t.get("components") or [],
                          how=t.get("how", ""), stride=t.get("stride") or [])
                   for i, t in enumerate(d["threats"])]
        words = frozenset(w for w in re.findall(r"[a-z][a-z-]{5,}", d["architecture"].lower()))
        out[d["name"]] = Scenario(d["name"], d["architecture"], "", threats, words)
    return out


@lru_cache(maxsize=1)
def load() -> dict[str, Scenario]:
    if DATASET == "cncf":
        return _load_cncf()
    out = {}
    for d in sorted(p for p in ACSE.iterdir() if (p / "threat-model.json").exists()):
        raw = json.loads((d / "threat-model.json").read_text())
        threats = [Threat(
            id=t.get("threatID", f"T{i}"), name=t.get("threatName", ""),
            components=t.get("affectedComponents", []),
            how=(t.get("vulnerabilityDetails") or {}).get("howItWorks", ""),
            stride=(t.get("frameworks") or {}).get("stride", []), cwe=t.get("cwe", ""))
            for i, t in enumerate(raw)]
        diagram = (d / "diagram.py").read_text(errors="replace")
        out[d.name] = Scenario(d.name, diagram, _cdk_text(d / "cdk"), threats, _services(diagram))
    return out


def jaccard(a, b) -> float:
    return len(a & b) / len(a | b) if a | b else 0.0


@lru_cache(maxsize=4)
def swaps(seed: int = 0) -> dict[str, dict[str, str]]:
    """{system: {"random": other, "nearest": other}}; random is a derangement (no self, a bijection)."""
    s = load()
    names = sorted(s)
    rng = random.Random(seed)
    while True:
        perm = names[:]
        rng.shuffle(perm)
        if all(a != b for a, b in zip(names, perm)):
            break
    out = {}
    for a, b in zip(names, perm):
        near = max((n for n in names if n != a),
                   key=lambda n: (jaccard(s[a].services, s[n].services), n))
        out[a] = {"random": b, "nearest": near}
    return out


if __name__ == "__main__":
    s = load()
    sw = swaps()
    print(len(s), "systems;", sum(len(x.threats) for x in s.values()), "threats")
    print("median diagram/cdk chars:",
          sorted(len(x.diagram) for x in s.values())[50], sorted(len(x.cdk) for x in s.values())[50])
    print("systems with empty service set:", sum(not x.services for x in s.values()))
    js = sorted(jaccard(s[a].services, s[sw[a]["nearest"]].services) for a in s)
    print("nearest-swap Jaccard: median %.2f, min %.2f" % (js[50], js[0]))
    for a in list(s)[:5]:
        print(f"  {a} -> random {sw[a]['random']}, nearest {sw[a]['nearest']}")


# ---------- memorisation probes: strip the title, or anonymise every label ----------
_NODE = re.compile(r"(\b[A-Za-z_]\w*)\s*=\s*([A-Z]\w*)\(\s*(['\"])(.*?)\3")
_LABEL = re.compile(r"\b([A-Z]\w*)\(\s*(['\"])(.*?)\2")


def _drop_comments(src: str) -> str:
    import io
    import tokenize
    try:
        toks = [t for t in tokenize.generate_tokens(io.StringIO(src).readline)
                if t.type != tokenize.COMMENT]
        return tokenize.untokenize(toks)
    except (tokenize.TokenError, SyntaxError, IndentationError):
        return "\n".join(re.sub(r"\s+#.*$|^\s*#.*$", "", ln) for ln in src.splitlines())


def _strip(diagram: str) -> str:
    d = re.sub(r'"""[\s\S]*?"""|\'\'\'[\s\S]*?\'\'\'', '""', diagram)
    d = _drop_comments(d)
    for k, f in enumerate(dict.fromkeys(re.findall(r"\bdef\s+(\w+)", d)), 1):
        d = re.sub(rf"\b{f}\b", f"build_{k}", d)
    d = re.sub(r"(?m)^\s*\n", "", d)
    d = re.sub(r"(Diagram\(\s*(?:name\s*=\s*)?)(['\"]).*?\2", r'\1"System"', d)
    d = re.sub(r"filename\s*=\s*(['\"]).*?\1", 'filename="system"', d)
    d = re.sub(r"(['\"]label['\"]\s*:\s*)(['\"]).*?\2", r'\1""', d)
    return d


def anonymise(diagram: str) -> tuple[str, dict[str, str]]:
    """Replace every node/cluster label with '<Class> k' and node variable names with n<k>.
    Returns (text, {alias: original label}) so model output can be mapped back before judging."""
    d = _strip(diagram)
    back, counts = {}, {}
    seen = {}

    def lab(m):
        cls, q, label = m.group(1), m.group(2), m.group(3)
        if cls in ("Diagram", "Edge"):
            return m.group(0)
        if label not in seen:
            counts[cls] = counts.get(cls, 0) + 1
            alias = f"{'Group' if cls == 'Cluster' else cls} {counts[cls]}"
            seen[label] = alias
            back[alias] = label
        return f'{cls}({q}{seen[label]}{q}'

    d = _LABEL.sub(lab, d)
    d = re.sub(r"(Edge\([^)]*?label\s*=\s*)(['\"]).*?\2", r'\1""', d)
    names = [v for v, *_ in _NODE.findall(d)]
    for k, v in enumerate(dict.fromkeys(names), 1):
        d = re.sub(rf"\b{re.escape(v)}\b", f"n{k}", d)
    return d, back


def deanonymise(threats: list[dict], back: dict[str, str]) -> list[dict]:
    keys = sorted(back, key=len, reverse=True)
    pat = re.compile("|".join(rf"\b{re.escape(k)}\b" for k in keys)) if keys else None
    sub = (lambda s: pat.sub(lambda m: back[m.group(0)], s)) if pat else (lambda s: s)
    return [{**t, "name": sub(t["name"]), "description": sub(t["description"]),
             "components": [sub(c) for c in t["components"]]} for t in threats]
