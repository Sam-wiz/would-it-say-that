"""Second dataset: CNCF security assessments (cncf/tag-security, cncf/toc; docs CC-BY-4.0).

Input  = architecture-only sections of each project's self-assessment (threat, known-issue,
         non-goal, limitation and incident sections are removed so the answer isn't leaked).
Gold   = the separate threat-model file, transcribed to JSON by an LLM (transcription, not
         generation) and spot-checked by hand. Higress keeps its threats inside the
         self-assessment, so that section becomes the gold list and is cut from the input.

  python3 src/cncf.py build --extractor droid:claude-sonnet-5
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from generate import parse_json  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "cncf" / "raw"
OUT = ROOT / "data" / "cncf" / "systems"

KEEP = re.compile(r"overview|background|actor|action|architecture|data ?flow|component|asset|trust|"
                  r"boundar|goals?\b|security (functions|boundary)|critical security|"
                  r"security[- ]relevant|system", re.I)
DROP = re.compile(r"non-?goal|threat|known|limitation|roadmap|issue|incident|disclos|vulnerab|"
                  r"attack|mitigat|risk|stride|compliance|development|appendix|case stud|"
                  r"metadata|security links|table of contents|self-assessment use|related proj|"
                  r"vendor|communication|ecosystem|cii|recommendation|action items|suggest", re.I)

GOLD_FILES = {  # project -> threat-model file(s) inside RAW/<project>/
    "cortex": ["threat-model.md"],
    "external-secrets": ["stride-threat-model.md"], "guardon": ["threat-model.md"],
    "karmada": ["threatmodeling.md"], "longhorn": ["threat-model.md"],
    "nats": ["threat-modeling.md"], "openkruise": ["threat-model.md"],
    "tikv": ["tikv-threat-model.md"], "volcano": ["threat-analysis.md"],
    "higress": ["self-assessment.md#threats"],
}


def sections(md: str):
    """Yield (level, heading, body) for each markdown heading."""
    parts = re.split(r"(?m)^(#{1,6})\s+(.*)$", md)
    yield 0, "", parts[0]
    for i in range(1, len(parts), 3):
        yield len(parts[i]), parts[i + 1].strip(), parts[i + 2]


def architecture_text(md: str) -> str:
    out, keep_at = [], None  # keep_at = level of the kept ancestor; None = not inside a kept section
    drop_at = None
    for lvl, head, body in sections(md):
        if lvl == 0:
            continue
        if drop_at is not None and lvl > drop_at:
            continue
        drop_at = None
        if keep_at is not None and lvl <= keep_at:
            keep_at = None
        if DROP.search(head):
            drop_at = lvl
            continue
        if keep_at is not None or KEEP.search(head):
            keep_at = lvl if keep_at is None else keep_at
            body = re.sub(r"!\[[^\]]*\]\([^)]*\)", "[figure]", body)
            out.append(f"{'#' * lvl} {head}\n{body.strip()}")
    text = "\n\n".join(out)
    text = re.sub(r"(?m)^.*\[[^\]]*\]\([^)]*(threat|audit|security-assessment)[^)]*\).*$", "", text, flags=re.I)
    text = re.sub(r"<[^>]+>", "", text)
    return re.sub(r"\n{3,}", "\n\n", text).strip()


def higress_threats_section(md: str) -> str:
    keep, out, at = False, [], None
    for lvl, head, body in sections(md):
        if lvl and re.search(r"threat", head, re.I):
            keep, at = True, lvl
        elif keep and lvl and lvl <= at:
            keep = False
        if keep:
            out.append(f"{'#' * lvl} {head}\n{body}")
    return "\n".join(out)


EXTRACT = """Below is an expert-written threat model document for the open-source project "{p}".
Transcribe every distinct threat it lists into JSON. Do NOT invent threats, merge distinct ones, or
add threats from general knowledge; if the document lists mitigations or controls without a threat,
skip them. Keep the document's own wording where possible.
Output: {{"threats": [{{"name": str, "components": [str], "how": str (1-3 sentences: the attack or
weakness as described), "stride": [str]}}]}}

DOCUMENT:
{doc}"""


def build(extractor: str):
    from llm import Router
    client = Router()
    OUT.mkdir(parents=True, exist_ok=True)
    for p, files in GOLD_FILES.items():
        sa = (RAW / p / "self-assessment.md").read_text(errors="replace")
        arch = architecture_text(sa)
        docs = []
        for f in files:
            if f.endswith("#threats"):
                docs.append(higress_threats_section((RAW / p / f.split("#")[0]).read_text()))
            else:
                docs.append((RAW / p / f).read_text(errors="replace"))
        r = client.chat(extractor, [{"role": "user", "content": EXTRACT.format(p=p, doc="\n\n".join(docs))}])
        threats = parse_json(r["text"]).get("threats", [])
        (OUT / f"{p}.json").write_text(json.dumps({"name": p, "architecture": arch, "threats": threats,
                                                    "source_files": files}, indent=1))
        leak = [w for w in ("threat", "attack", "vulnerab", "CVE-") if w.lower() in arch.lower()]
        print(f"{p:18s} arch {len(arch):6d} chars  gold threats {len(threats):3d}  leak-words {leak}")


if __name__ == "__main__":
    if sys.argv[1:2] == ["preview"]:
        for p in GOLD_FILES:
            a = architecture_text((RAW / p / "self-assessment.md").read_text(errors="replace"))
            heads = [h for h in re.findall(r"(?m)^#+ (.*)$", a)]
            print(f"{p:18s} {len(a):6d} chars | {heads[:12]}")
    elif sys.argv[1:2] == ["build"]:
        ext = sys.argv[sys.argv.index("--extractor") + 1] if "--extractor" in sys.argv else "droid:claude-sonnet-5"
        build(ext)
