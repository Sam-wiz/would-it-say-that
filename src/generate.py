"""Threat-model generators: four agent setups + two no-architecture controls.

Every setup returns a ranked list of at most MAX_THREATS threats:
  {"name", "components": [...], "description", "stride": [...]}
Setups:
  single       one prompt
  stride_comp  enumerate components -> STRIDE per component group -> consolidate
  planner      plan (assets, entry points, boundaries) -> execute plan
  critic       draft -> critique (generic / unsupported / missing) -> revise
Controls (no architecture given):
  generic      fixed STRIDE cloud checklist, no model call
  name_only    model sees only the scenario's directory name (memorisation probe)
"""
from __future__ import annotations

import json
import os
import re

from data import Scenario

MAX_THREATS = 20

from data import DATASET  # noqa: E402

KIND = {"acse": "AWS architecture", "cncf": "open-source cloud-native project"}[DATASET]
KIND_NAMED = {"acse": "An AWS reference architecture", "cncf": "An open-source cloud-native (CNCF) project"}[DATASET]

SYS = (f"You are a senior cloud security engineer writing a threat model for a specific {KIND}. "
       "Be concrete: name the components involved and how the attack works in this "
       "system. Respond with JSON only, no prose outside the JSON.")

SCHEMA = ('{"threats": [{"name": str, "components": [str, ...], "description": str '
          '(2-3 sentences: how the attack works here and what it gains), '
          '"stride": [one or more of Spoofing, Tampering, Repudiation, Information Disclosure, '
          'Denial of Service, Elevation of Privilege]}]}')

TASK = (f"List the most important security threats to this system, most important first, at most "
        f"{MAX_THREATS}. Output schema:\n{SCHEMA}")


def parse_json(text: str):
    """Pull the last top-level JSON object/array out of a model reply (handles fences, think tags)."""
    text = re.sub(r"<think>.*?</think>", "", text, flags=re.S)
    m = re.findall(r"```(?:json)?\s*(.*?)```", text, flags=re.S)
    cands = m[::-1] + [text]
    for c in cands:
        c = c.strip()
        for opener, closer in (("{", "}"), ("[", "]")):
            i, j = c.find(opener), c.rfind(closer)
            if i != -1 and j > i:
                try:
                    return json.loads(c[i:j + 1])
                except json.JSONDecodeError:
                    pass
    raise ValueError("no JSON found")


def _threats(obj) -> list[dict]:
    lst = obj.get("threats", []) if isinstance(obj, dict) else obj
    out = []
    for t in lst if isinstance(lst, list) else []:
        if isinstance(t, dict) and t.get("name"):
            comps = t.get("components") or []
            out.append({"name": str(t["name"]).strip(),
                        "components": [str(c) for c in comps] if isinstance(comps, list) else [str(comps)],
                        "description": str(t.get("description", "")).strip(),
                        "stride": t.get("stride") or []})
    return out[:MAX_THREATS]


class Gen:
    def __init__(self, client, model, max_tokens=16000):
        self.c, self.model, self.max_tokens = client, model, max_tokens
        self.trace: list[dict] = []

    def ask(self, user: str, step: str, want_json=True, retries=2):
        msgs = [{"role": "system", "content": SYS}, {"role": "user", "content": user}]
        # GEN_LONG_RETRY (off by default): one extra call with a bigger output budget when a reply was
        # cut off by max_tokens. Used only for the GLM-5.3 gap fill, whose reasoning ran past 16k.
        long_budget, used_long = int(os.environ.get("GEN_LONG_RETRY", "0")), False
        for k in range(retries + 1):
            # temperature 0 + cache means a retry would return the same reply; vary seed via extra
            r = self.c.chat(self.model, msgs, max_tokens=self.max_tokens,
                            **({"seed": k} if k else {}))
            self.trace.append({"step": step, "text": r["text"], "usage": r["usage"],
                               "finish": r["finish"]})
            if not want_json:
                return r["text"]
            try:
                return parse_json(r["text"])
            except ValueError:
                if long_budget and not used_long and r["finish"] == "length":
                    used_long = True
                    r = self.c.chat(self.model, msgs, max_tokens=long_budget)
                    self.trace.append({"step": step + "_long", "text": r["text"], "usage": r["usage"],
                                       "finish": r["finish"]})
                    try:
                        return parse_json(r["text"])
                    except ValueError:
                        pass
                continue
        raise ValueError(f"{self.model}/{step}: unparseable after {retries + 1} tries")


def single(g: Gen, sc: Scenario, inp: str):
    return _threats(g.ask(f"{sc.system_text(inp)}\n\n{TASK}", "single"))


def stride_comp(g: Gen, sc: Scenario, inp: str):
    sysd = sc.system_text(inp)
    comps = g.ask(f"{sysd}\n\nList the system's components and the data flows between them. "
                  'Output: {"components": [{"name": str, "role": str}], '
                  '"flows": [{"from": str, "to": str, "data": str}]}', "components")
    items = comps.get("components", []) if isinstance(comps, dict) else []
    names = [c.get("name") if isinstance(c, dict) else str(c) for c in items][:16]
    flows = json.dumps(comps.get("flows", [])[:40]) if isinstance(comps, dict) else "[]"
    found = []
    for i in range(0, len(names), 4):
        grp = names[i:i + 4]
        r = g.ask(f"{sysd}\n\nData flows: {flows}\n\nFor each of these components: {grp}, go through "
                  "Spoofing, Tampering, Repudiation, Information Disclosure, Denial of Service and "
                  "Elevation of Privilege, and list only threats that genuinely apply to that component "
                  f"in this system. Output schema:\n{SCHEMA}", f"stride_{i // 4}")
        found += _threats(r)
    merged = g.ask(f"{sysd}\n\nCandidate threats found per component:\n{json.dumps(found)}\n\n"
                   "Merge duplicates and keep the most important threats, most important first, at most "
                   f"{MAX_THREATS}. Output schema:\n{SCHEMA}", "consolidate")
    return _threats(merged)


def planner(g: Gen, sc: Scenario, inp: str):
    sysd = sc.system_text(inp)
    plan = g.ask(f"{sysd}\n\nBefore threat modelling, write an analysis plan for this system: "
                 "the assets worth protecting, entry points, trust boundaries, likely attacker profiles, "
                 'and the order in which to analyse them. Output: {"assets": [...], "entry_points": [...], '
                 '"trust_boundaries": [...], "attackers": [...], "steps": [...]}', "plan")
    return _threats(g.ask(f"{sysd}\n\nAnalysis plan:\n{json.dumps(plan)}\n\nFollow the plan. {TASK}",
                          "execute"))


def critic(g: Gen, sc: Scenario, inp: str):
    sysd = sc.system_text(inp)
    draft = _threats(g.ask(f"{sysd}\n\n{TASK}", "draft"))
    crit = g.ask(f"{sysd}\n\nDraft threat model:\n{json.dumps(draft)}\n\nReview the draft as a "
                 "senior reviewer. Identify (a) threats that are generic and would apply to almost any "
                 "cloud system, (b) threats not supported by this architecture, (c) important "
                 'system-specific threats that are missing. Output: {"generic": [names], '
                 '"unsupported": [names], "missing": [short descriptions], "notes": str}', "critique")
    return _threats(g.ask(f"{sysd}\n\nDraft threat model:\n{json.dumps(draft)}\n\nReviewer feedback:\n"
                          f"{json.dumps(crit)}\n\nRevise the threat model using the feedback. {TASK}",
                          "revise"))


BASELINE_ROWS = ["none/generic/fixed", "diagram/template/checklist_inst", "diagram/template/comp_stride",
                 "diagram/baseline/b1_library", "diagram/baseline/b2_nn1", "diagram/baseline/b2_nn2",
                 "diagram/baseline/b2_nn3"]


def baseline_threats(system: str) -> list[dict]:
    """Own-system outputs of the Exp 1 baselines, de-duplicated by name (Exp 2 residual prompt).

    Not used for any result in the paper: the residual prompt was run only in the sprint report, and this name-only
    de-duplication drops every checklist_inst item there (see the sprint ERRATA)."""
    root, seen, out = os.path.dirname(os.path.dirname(os.path.abspath(__file__))), set(), []
    for rel in BASELINE_ROWS:
        p = os.path.join(root, "runs", "gen", rel, f"{system}.json")
        if not os.path.exists(p):
            continue
        for t in json.load(open(p))["threats"]:
            k = t["name"].strip().lower()
            if k not in seen:
                seen.add(k)
                out.append(t)
    return out


def residual(g: Gen, sc: Scenario, inp: str):
    lines = "\n".join(f"- {t['name']} [{', '.join(t['components'][:3])}]" for t in baseline_threats(sc.name))
    return _threats(g.ask(
        f"{sc.system_text(inp)}\n\nA generic checklist, component-by-component templates and threat libraries "
        f"mined from other systems have already produced these candidate threats for this system. Treat them "
        f"as covered; do not repeat or rephrase them:\n{lines}\n\nList up to {MAX_THREATS} further important "
        f"security threats to THIS system that the list above does not cover, most important first. "
        f"Output schema:\n{SCHEMA}", "residual"))


def name_only(g: Gen, sc: Scenario, inp: str):
    title = sc.name.replace("-", " ")
    return _threats(g.ask(f"{KIND_NAMED} is called \"{title}\". You are not given "
                          f"its diagram or code. {TASK}", "name_only"))


GENERIC = [  # fixed, system-agnostic STRIDE checklist; written once, never tuned on gold lists
    ("Overly permissive IAM roles and policies", ["IAM"], "Roles or policies grant broader permissions than needed, so a compromised principal can access or modify unrelated resources.", ["Elevation of Privilege"]),
    ("Publicly accessible or misconfigured storage buckets", ["S3"], "Bucket policies or ACLs allow public or cross-account read/write, exposing or altering stored data.", ["Information Disclosure", "Tampering"]),
    ("Unencrypted data at rest", ["Database", "Storage"], "Data stores lack encryption or use poorly managed keys, so stolen snapshots or media reveal data.", ["Information Disclosure"]),
    ("Unencrypted data in transit", ["Network", "API"], "Traffic between components or clients is not protected by TLS, allowing interception or modification.", ["Information Disclosure", "Tampering"]),
    ("Insufficient logging and monitoring", ["CloudTrail", "CloudWatch"], "Missing or incomplete audit logs and alerts let attacks and misuse go undetected and unattributed.", ["Repudiation"]),
    ("Denial of service through resource exhaustion", ["API", "Compute"], "Floods of requests or expensive operations exhaust capacity, quotas or budget and make the service unavailable.", ["Denial of Service"]),
    ("Credential and secret leakage", ["Secrets", "Compute"], "Hard-coded keys, secrets in environment variables or logs, or long-lived credentials are exposed and reused by attackers.", ["Information Disclosure", "Spoofing"]),
    ("Weak authentication of users or API clients", ["API Gateway", "Cognito"], "Missing MFA, weak tokens or unauthenticated endpoints let attackers impersonate legitimate users.", ["Spoofing"]),
    ("Broken authorization and access control", ["API", "Application"], "Missing per-request authorization checks let users access or modify other users' data or admin functions.", ["Elevation of Privilege", "Information Disclosure"]),
    ("Injection attacks through unvalidated input", ["Application", "Lambda"], "Untrusted input reaches queries, commands or templates, letting attackers run code or read data.", ["Tampering", "Elevation of Privilege"]),
    ("Overly permissive network security groups", ["VPC", "Security Group"], "Security groups or NACLs expose management ports or internal services to the internet.", ["Elevation of Privilege", "Information Disclosure"]),
    ("Vulnerable or unpatched dependencies and images", ["Compute", "Containers"], "Outdated packages, AMIs or container images contain known vulnerabilities that attackers exploit.", ["Elevation of Privilege"]),
    ("Data tampering in queues or pipelines", ["SQS", "SNS", "Kinesis"], "Attackers with write access inject or modify messages, corrupting downstream processing.", ["Tampering"]),
    ("Cross-tenant or cross-account data exposure", ["Multi-tenant", "Accounts"], "Weak isolation between tenants or accounts lets one party read another's data.", ["Information Disclosure"]),
    ("Supply chain compromise of the CI/CD pipeline", ["CI/CD"], "Compromised build tools, repositories or artifacts push malicious code into production.", ["Tampering", "Elevation of Privilege"]),
    ("Insecure backups and snapshots", ["Backup"], "Backups or snapshots are shared, unencrypted or not access-controlled, leaking data or enabling rollback of tampered state.", ["Information Disclosure", "Tampering"]),
    ("Misconfigured KMS key policies", ["KMS"], "Key policies grant decrypt or admin rights too broadly, defeating encryption.", ["Elevation of Privilege", "Information Disclosure"]),
    ("Sensitive data written to logs", ["CloudWatch Logs"], "Application logs capture personal data, tokens or secrets readable by anyone with log access.", ["Information Disclosure"]),
    ("Account takeover of administrative users", ["IAM", "Console"], "Phished or reused admin credentials give attackers full control of the AWS account.", ["Spoofing", "Elevation of Privilege"]),
    ("Lack of rate limiting and abuse controls", ["API Gateway", "WAF"], "Without throttling or WAF rules, attackers brute-force credentials, scrape data or run up costs.", ["Denial of Service", "Spoofing"]),
]


def generic(*_):
    return [{"name": n, "components": c, "description": d, "stride": s} for n, c, d, s in GENERIC]


SETUPS = {"single": single, "stride_comp": stride_comp, "planner": planner, "critic": critic,
          "name_only": name_only, "residual": residual}
