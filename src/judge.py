"""LLM matcher: which reference threats does a candidate list cover?

The judge sees two numbered lists only (no system description, no hint whether the reference
list belongs to the same system), so own and swap scoring use an identical prompt.
Modes:
  lenient  same security concern / kind of weakness (how coverage is usually scored)
  strict   same attack mechanism against the same or an equivalent component or data path
"""
from __future__ import annotations

import re

from generate import parse_json

RULES = {
    "lenient": ("A reference threat is COVERED if some candidate describes the same security concern "
                "(the same kind of attack or weakness), even if worded differently, less detailed, or "
                "naming components differently."),
    "strict": ("A reference threat is COVERED only if some candidate describes the same attack "
               "mechanism against the same or a clearly equivalent component or data path. Sharing a "
               "broad category (e.g. both are 'access control' or both are 'denial of service') is NOT "
               "enough; the candidate must target what the reference targets, in the way it does."),
    # v2 (2026-11-18, after decoy validation): the judge must check the component first.
    "strict_v2": ("Decide in two steps. (1) TARGET: does the candidate name at least one of the "
                  "reference's components (or the same AWS service playing the same role)? If the "
                  "candidate is about a different component or service, the answer is NO and the "
                  "reference is not covered, however similar the attack type. (2) MECHANISM: does the "
                  "candidate describe the same attack or weakness, not just the same broad category "
                  "(e.g. 'access control', 'denial of service', 'logging')? A reference is COVERED only "
                  "if both steps are YES. If the reference's components are vague (e.g. 'All services'), "
                  "step 1 is YES only if the candidate is equally system-wide."),
}

SYS = "You are a careful security reviewer comparing two threat lists. Respond with JSON only."


def fmt_ref(threats) -> str:
    return "\n".join(f"R{i + 1}. {t.name} | components: {', '.join(t.components)} | {t.how}"
                     for i, t in enumerate(threats))


def fmt_cand(threats) -> str:
    return "\n".join(f"C{i + 1}. {t['name']} | components: {', '.join(t['components'])} | "
                     f"{t['description']}" for i, t in enumerate(threats))


def prompt(ref, cand, mode) -> str:
    return (f"REFERENCE threats:\n{fmt_ref(ref)}\n\nCANDIDATE threats:\n{fmt_cand(cand)}\n\n"
            f"{RULES[mode]}\n\nFor every reference threat, list the candidate ids that cover it "
            "(empty list if none) and give a reason of at most 15 words. Output: "
            '{"matches": [{"ref": "R1", "cands": ["C3"], "why": str}, ...]} with one entry per '
            "reference threat, in order.")


NO_THINK = {"chat_template_kwargs": {"thinking": False, "enable_thinking": False}}


# Two-step judge (2026-12-07, review follow-up): strict_v2's two checks as two separate calls.
# Step 1 sees both lists and decides TARGET only; step 2 sees, for each reference, only the candidates
# that passed step 1 and decides MECHANISM only. Covered = passed both calls.
TARGET_RULE = ("A candidate TARGETS a reference threat if it names at least one of the reference's components "
               "(or the same cloud service or component playing the same role). Ignore what attack or weakness "
               "either describes; judge the component only. If the reference's components are vague (e.g. 'All "
               "services'), a candidate targets it only if it is equally system-wide.")


def mech_prompt(ref, cand, subsets) -> str:
    blocks = []
    for i, cs in enumerate(subsets):
        if cs:
            t = ref[i]
            blocks.append(f"R{i + 1}. {t.name} | {t.how}\n" + "\n".join(
                f"  C{c + 1}. {cand[c]['name']} | {cand[c]['description']}" for c in cs))
    return ("Each reference threat below is followed by candidate threats about the same component.\n\n"
            + "\n\n".join(blocks) + "\n\nFor each reference, list the candidates that describe the same attack "
            "or weakness, not just the same broad category (e.g. 'access control', 'denial of service', "
            "'logging'). Give a reason of at most 15 words. Output: "
            '{"matches": [{"ref": "R1", "cands": ["C3"], "why": str}, ...]} with one entry per reference shown.')


def _ask(client, model, ref, cand, text, max_tokens, retries, extra):
    msgs = [{"role": "system", "content": SYS}, {"role": "user", "content": text}]
    last = None
    for k in range(retries + 1):
        r = client.chat(model, msgs, max_tokens=max_tokens, **(extra or {}), **({"seed": k} if k else {}))
        try:
            obj = parse_json(r["text"])
            rows = obj.get("matches", []) if isinstance(obj, dict) else obj
            out = [[] for _ in ref]
            for row in rows:
                m = re.search(r"\d+", str(row.get("ref", "")))
                if not m:
                    continue
                i = int(m.group()) - 1
                cs = [int(d) - 1 for c in row.get("cands") or [] for d in re.findall(r"\d+", str(c))[:1]]
                if 0 <= i < len(ref):
                    out[i] = sorted(set(out[i]) | {c for c in cs if 0 <= c < len(cand)})
            return out, rows, r["usage"]
        except (ValueError, TypeError, AttributeError) as e:
            last = e
    raise ValueError(f"judge {model}: unparseable ({last})")


def match_twostep(client, model, ref, cand, max_tokens=16000, retries=2, extra=None) -> dict:
    text1 = (f"REFERENCE threats:\n{fmt_ref(ref)}\n\nCANDIDATE threats:\n{fmt_cand(cand)}\n\n{TARGET_RULE}\n\n"
             "For every reference threat, list the candidate ids that target it (empty list if none) and give a "
             'reason of at most 15 words. Output: {"matches": [{"ref": "R1", "cands": ["C3"], "why": str}, ...]} '
             "with one entry per reference threat, in order.")
    target, raw1, u1 = _ask(client, model, ref, cand, text1, max_tokens, retries, extra)
    if not any(target):
        return {"ref_cands": target, "target": target, "n_cand": len(cand), "raw": [raw1, []], "usage": [u1]}
    mech, raw2, u2 = _ask(client, model, ref, cand, mech_prompt(ref, cand, target), max_tokens, retries, extra)
    both = [sorted(set(t) & set(m)) for t, m in zip(target, mech)]
    return {"ref_cands": both, "target": target, "n_cand": len(cand), "raw": [raw1, raw2], "usage": [u1, u2]}


def match(client, model, ref, cand, mode, max_tokens=16000, retries=2, extra=None) -> dict:
    """Returns {"ref_cands": [[candidate indices covering ref i], ...], "n_cand", "raw"}."""
    if not cand:
        return {"ref_cands": [[] for _ in ref], "n_cand": 0, "raw": []}
    if mode == "twostep":
        return match_twostep(client, model, ref, cand, max_tokens, retries, extra)
    msgs = [{"role": "system", "content": SYS}, {"role": "user", "content": prompt(ref, cand, mode)}]
    last = None
    for k in range(retries + 1):
        r = client.chat(model, msgs, max_tokens=max_tokens, **(extra or {}), **({"seed": k} if k else {}))
        try:
            obj = parse_json(r["text"])
            rows = obj.get("matches", []) if isinstance(obj, dict) else obj
            ref_cands, seen = [[] for _ in ref], set()
            for row in rows:
                m = re.search(r"\d+", str(row.get("ref", "")))
                if not m:
                    continue
                i = int(m.group()) - 1
                cs = [int(d) - 1 for c in row.get("cands") or [] for d in re.findall(r"\d+", str(c))[:1]]
                cs = [c for c in cs if 0 <= c < len(cand)]
                if 0 <= i < len(ref):
                    ref_cands[i] = sorted(set(ref_cands[i]) | set(cs))
                    seen.add(i)
            missing = [i for i in range(len(ref)) if i not in seen]
            if missing and k < retries:  # incomplete reply: a left-out reference must not silently count as a miss
                last = ValueError(f"{len(missing)} of {len(ref)} references missing")
                continue
            out = {"ref_cands": ref_cands, "n_cand": len(cand), "raw": rows, "usage": r["usage"]}
            if missing:
                out["missing"] = missing  # still incomplete after retries; reported by src/missing_report.py
            return out
        except (ValueError, TypeError, AttributeError) as e:
            last = e
    raise ValueError(f"judge {model}: unparseable ({last})")
