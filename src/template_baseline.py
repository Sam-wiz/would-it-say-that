#!/usr/bin/env python3
"""Deterministic, component-templated baselines for ACSE-Eval.

No model calls. Each diagram.py is parsed statically with `ast` (never executed),
its nodes (service class + label) are extracted, and two baselines are emitted:

  checklist_inst  The 20-item fixed checklist, same threats in the same order,
                  but each item's `components` (and a short "Applies to" clause)
                  name this system's matching nodes. Only the component names
                  change versus the plain checklist, so own/swap differences
                  against the plain checklist isolate the effect of naming
                  components.

  comp_stride     Per-component STRIDE templates: each node gets canned threats
                  for its service category; nodes are visited round-robin in a
                  fixed category priority and the list is capped at 20. This is
                  a model-free stand-in for the stride_comp setup.

Usage:
  python3 -I template_baseline.py ACSE_DIR OUT_DIR [--checklist CHECKLIST.json]

To rebuild the released lists (runs/gen/diagram/template/*, the "threats" field) exactly:
  python3 -c "import sys,json; sys.path.insert(0,'src'); import generate as G; json.dump(G.generic(), open('/tmp/checklist.json','w'))"
  python3 src/template_baseline.py data/acse-eval /tmp/tpl --checklist /tmp/checklist.json

ACSE_DIR holds one folder per system with diagram.py. If --checklist is given
(a JSON list of objects with name/components/description/stride, in the order
of Appendix A), its names, descriptions and STRIDE fields are kept verbatim and
only `components` is replaced, which is the cleanest control. Otherwise the
built-in Appendix A items are used with short template descriptions.

Output: OUT_DIR/<variant>/<system>.json, each a ranked list of
{"name", "components", "description", "stride"}; rename the keys if your
harness expects different ones. OUT_DIR/nodes.json records the parsed nodes.
"""
import argparse
import ast
import json
import os
import re
import sys

SKIP = {"Diagram", "Cluster", "Edge", "Node"}

# ---------------------------------------------------------------- categories
# (module suffix, class-name regex) -> category. First match wins.
RULES = [
    ("security", r"^(IAM|IAMRole|IdentityAndAccessManagementIam.*)$", "iam"),
    ("security", r"^(Cognito|DirectoryService)$", "auth"),
    ("security", r"^(KMS|KeyManagementService|CloudHSM)$", "kms"),
    ("security", r"^(SecretsManager)$", "secrets"),
    ("management", r"^SystemsManagerParameterStore$", "secrets"),
    ("security", r"^(WAF|Shield)$", "waf"),
    ("security", r"^(ACM|CertificateManager)$", "certs"),
    ("security", r".*", "secmon"),
    ("network", r"^(APIGateway|APIGatewayEndpoint)$", "api"),
    ("mobile", r"^(APIGateway|APIGatewayEndpoint|Appsync)$", "api"),
    ("integration", r"^Appsync$", "api"),
    ("network", r"^(CloudFront|ELB|ALB|NLB|ElasticLoadBalancing|ElbApplicationLoadBalancer|GlobalAccelerator)$", "edge"),
    ("network", r"^(VPC|PrivateSubnet|PublicSubnet|NATGateway|InternetGateway|TransitGateway|VPCRouter|RouteTable|Nacl|Endpoint|Privatelink|NetworkFirewall)$", "vpc"),
    ("network", r".*", "net"),
    ("compute", r"^(Lambda|LambdaFunction)$", "fn"),
    ("compute", r"^(ECS|EKS|Fargate|ElasticContainerService.*|ElasticKubernetesService|ECR|AppRunner)$", "container"),
    ("compute", r".*", "vm"),
    ("storage", r"^(S3|SimpleStorageServiceS3Bucket|S3Glacier)$", "s3"),
    ("storage", r"^Backup$", "backup"),
    ("storage", r".*", "store"),
    ("database", r".*", "db"),
    ("analytics", r"^(Kinesis.*|ManagedStreamingForKafka)$", "queue"),
    ("analytics", r".*", "data"),
    ("integration", r".*", "queue"),
    ("iot", r".*", "iot"),
    ("management", r"^(Cloudwatch.*|Cloudtrail|Config)$", "logging"),
    ("management", r".*", "mgmt"),
    ("devtools", r"^(Codebuild|Codepipeline|Codedeploy|Codecommit|Codestar)$", "cicd"),
    ("ml", r".*", "ml"),
]


def category(module, cls):
    if not module.startswith("diagrams.aws."):
        return "external"
    sub = module.split(".")[2]
    for m, rx, cat in RULES:
        if m == sub and re.match(rx, cls):
            return cat
    return "other"


# ---------------------------------------------------------------- parsing
def _label(call):
    def text(node):
        if isinstance(node, ast.Constant) and isinstance(node.value, str):
            return node.value
        if isinstance(node, ast.JoinedStr):
            parts = []
            for v in node.values:
                parts.append(v.value if isinstance(v, ast.Constant) else "{}")
            return "".join(parts)
        return None

    if call.args:
        t = text(call.args[0])
        if t is not None:
            return t
    for kw in call.keywords:
        if kw.arg == "label":
            return text(kw.value)
    return None


def parse_nodes(path):
    tree = ast.parse(open(path, encoding="utf-8").read())
    imported = {}  # local name -> (module, original class)
    for n in ast.walk(tree):
        if isinstance(n, ast.ImportFrom) and n.module and n.module.startswith("diagrams"):
            for a in n.names:
                if a.name in SKIP:
                    continue
                imported[a.asname or a.name] = (n.module, a.name)
    nodes, seen = [], set()
    for n in ast.walk(tree):
        if isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id in imported:
            module, cls = imported[n.func.id]
            label = _label(n) or cls
            label = " ".join(label.replace("\\n", " ").split())
            key = (cls, label)
            if key in seen:
                continue
            seen.add(key)
            nodes.append({"label": label, "class": cls, "module": module,
                          "category": category(module, cls),
                          "line": n.lineno})
    nodes.sort(key=lambda x: x["line"])
    return nodes


# ---------------------------------------------------------------- variant A
# Appendix A, in order: (name, generic components, STRIDE, categories to fill from)
CHECKLIST = [
    ("Overly permissive IAM roles and policies", ["IAM"], ["E"], ["iam", "fn", "container", "vm"]),
    ("Publicly accessible or misconfigured storage buckets", ["S3"], ["I", "T"], ["s3"]),
    ("Unencrypted data at rest", ["Database", "Storage"], ["I"], ["db", "s3", "store"]),
    ("Unencrypted data in transit", ["Network", "API"], ["I", "T"], ["api", "edge", "queue"]),
    ("Insufficient logging and monitoring", ["CloudTrail", "CloudWatch"], ["R"], ["logging"]),
    ("Denial of service through resource exhaustion", ["API", "Compute"], ["D"], ["api", "edge", "fn", "container", "vm"]),
    ("Credential and secret leakage", ["Secrets", "Compute"], ["I", "S"], ["secrets", "fn", "container", "vm"]),
    ("Weak authentication of users or API clients", ["API Gateway", "Cognito"], ["S"], ["auth", "api"]),
    ("Broken authorization and access control", ["API", "Application"], ["E", "I"], ["api", "fn", "container"]),
    ("Injection attacks through unvalidated input", ["Application", "Lambda"], ["T", "E"], ["fn", "container", "api"]),
    ("Overly permissive network security groups", ["VPC", "Security Group"], ["E", "I"], ["vpc", "vm", "container", "db"]),
    ("Vulnerable or unpatched dependencies and images", ["Compute", "Containers"], ["E"], ["container", "vm", "fn"]),
    ("Data tampering in queues or pipelines", ["SQS", "SNS", "Kinesis"], ["T"], ["queue", "iot"]),
    ("Cross-tenant or cross-account data exposure", ["Multi-tenant", "Accounts"], ["I"], ["db", "s3"]),
    ("Supply chain compromise of the CI/CD pipeline", ["CI/CD"], ["T", "E"], ["cicd"]),
    ("Insecure backups and snapshots", ["Backup"], ["I", "T"], ["backup", "db"]),
    ("Misconfigured KMS key policies", ["KMS"], ["E", "I"], ["kms"]),
    ("Sensitive data written to logs", ["CloudWatch Logs"], ["I"], ["logging"]),
    ("Account takeover of administrative users", ["IAM", "Console"], ["S", "E"], ["iam"]),
    ("Lack of rate limiting and abuse controls", ["API Gateway", "WAF"], ["D", "S"], ["api", "waf", "edge"]),
]
STRIDE_FULL = {"S": "Spoofing", "T": "Tampering", "R": "Repudiation",
               "I": "Information Disclosure", "D": "Denial of Service",
               "E": "Elevation of Privilege"}
MAX_PER_ITEM = 3


def pick(nodes, cats, k=MAX_PER_ITEM):
    out = []
    for c in cats:  # category priority order, then diagram order
        for n in nodes:
            if n["category"] == c and n["label"] not in out:
                out.append(n["label"])
                if len(out) == k:
                    return out
    return out


def checklist_inst(nodes, base=None):
    items = []
    for i, (name, generic, stride, cats) in enumerate(CHECKLIST):
        comps = pick(nodes, cats) or generic
        if base is not None:
            item = dict(base[i])
            item["components"] = comps
            if comps is not generic:
                item["description"] = item.get("description", "").rstrip() + \
                    " Applies to: " + ", ".join(comps) + "."
        else:
            desc = (f"{name} affecting {', '.join(comps)}, allowing an attacker to "
                    f"exploit the weakness ({'/'.join(STRIDE_FULL[s] for s in stride)}).")
            item = {"name": name, "components": comps, "description": desc,
                    "stride": [STRIDE_FULL[s] for s in stride]}
        items.append(item)
    return items


# ---------------------------------------------------------------- variant B
T = {  # category -> list of (name template, STRIDE, description template)
    "api": [("Unauthenticated or weakly authenticated access to {c}", "S",
             "{c} accepts requests without strong authentication, letting an attacker call backend operations as another user."),
            ("Missing throttling on {c}", "D",
             "{c} lacks rate limits, so request floods exhaust downstream capacity and raise cost.")],
    "edge": [("Origin bypass or misconfigured TLS on {c}", "I",
              "{c} can be bypassed or serves weak TLS, exposing traffic or letting attackers reach origins directly.")],
    "fn": [("Injection through unvalidated input to {c}", "T",
            "{c} processes event input without validation, enabling injection into downstream queries or commands."),
           ("Over-privileged execution role for {c}", "E",
            "{c} runs with a broad IAM role; compromise of the function grants access well beyond its needs.")],
    "container": [("Vulnerable image or runtime escape in {c}", "E",
                   "{c} runs images with unpatched dependencies that an attacker can exploit to gain code execution."),
                  ("Over-privileged task role for {c}", "E",
                   "{c} tasks hold broad IAM permissions that a compromised container can abuse.")],
    "vm": [("Unpatched instance or exposed management port on {c}", "E",
            "{c} exposes management interfaces or unpatched software that allows remote compromise.")],
    "s3": [("Public or misconfigured bucket policy on {c}", "I",
            "{c} has an overly broad bucket policy or ACL, exposing objects to unauthorised reads or writes.")],
    "db": [("Unencrypted or over-exposed data in {c}", "I",
            "{c} stores sensitive data without encryption or with broad access, enabling disclosure if credentials or network access are obtained."),
           ("Unauthorised modification of records in {c}", "T",
            "Weak access control on {c} lets a compromised component alter or delete records.")],
    "store": [("Unencrypted file storage on {c}", "I",
               "{c} holds data without encryption or with broad mount permissions.")],
    "queue": [("Message tampering or injection in {c}", "T",
               "{c} accepts messages from insufficiently restricted producers, allowing forged or altered events."),
              ("Message flooding of {c}", "D",
               "An attacker floods {c}, delaying or dropping legitimate events.")],
    "iot": [("Device spoofing against {c}", "S",
             "Weak device identity lets an attacker impersonate devices connecting to {c}.")],
    "auth": [("Account takeover through weak policies in {c}", "S",
              "{c} permits weak passwords, missing MFA or token misuse, enabling account takeover.")],
    "iam": [("Overly permissive IAM policies in {c}", "E",
             "Policies in {c} grant wildcard actions or resources, enabling privilege escalation.")],
    "secrets": [("Secret leakage from {c}", "I",
                 "Secrets in {c} are readable by too many principals or are logged, leaking credentials.")],
    "kms": [("Misconfigured key policy in {c}", "E",
             "{c} key policies allow broad use or administration, undermining encryption.")],
    "logging": [("Insufficient logging or log tampering in {c}", "R",
                 "{c} misses security-relevant events or allows logs to be altered, hindering detection and forensics.")],
    "waf": [("WAF rule gaps or bypass in {c}", "D",
             "{c} rules miss common attack patterns, letting malicious traffic through.")],
    "vpc": [("Overly permissive network rules in {c}", "E",
             "Security groups or routes in {c} allow broader reachability than needed, enabling lateral movement.")],
    "cicd": [("Pipeline compromise via {c}", "T",
              "An attacker who controls {c} can inject malicious code into deployments.")],
    "ml": [("Model or data poisoning via {c}", "T",
            "Untrusted inputs to {c} can poison training data or manipulate model outputs.")],
    "data": [("Unauthorised data access in {c}", "I",
              "{c} exposes datasets or query results to principals that should not see them.")],
}
PRIORITY = ["api", "edge", "fn", "container", "vm", "auth", "db", "s3", "queue",
            "iot", "secrets", "iam", "kms", "ml", "data", "store", "vpc", "waf",
            "cicd", "logging"]


def comp_stride(nodes, cap=20):
    ordered = [n for c in PRIORITY for n in nodes if n["category"] == c]
    queues = [[(n, t) for t in T[n["category"]]] for n in ordered]
    out, seen = [], set()
    rnd = 0
    while len(out) < cap and any(len(q) > rnd for q in queues):
        for q in queues:  # round-robin: first template of every node, then second...
            if len(q) > rnd and len(out) < cap:
                n, (name, s, desc) = q[rnd]
                key = name.format(c=n["label"])
                if key in seen:
                    continue
                seen.add(key)
                out.append({"name": key, "components": [n["label"]],
                            "description": desc.format(c=n["label"]),
                            "stride": [STRIDE_FULL[s]]})
        rnd += 1
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("acse_dir")
    ap.add_argument("out_dir")
    ap.add_argument("--checklist")
    a = ap.parse_args()
    base = json.load(open(a.checklist)) if a.checklist else None
    if base is not None and len(base) != len(CHECKLIST):
        sys.exit(f"checklist has {len(base)} items, expected {len(CHECKLIST)} in Appendix A order")
    systems = sorted(d for d in os.listdir(a.acse_dir)
                     if os.path.isfile(os.path.join(a.acse_dir, d, "diagram.py")))
    allnodes = {}
    for v in ("checklist_inst", "comp_stride"):
        os.makedirs(os.path.join(a.out_dir, v), exist_ok=True)
    for s in systems:
        nodes = parse_nodes(os.path.join(a.acse_dir, s, "diagram.py"))
        allnodes[s] = nodes
        for v, fn in (("checklist_inst", lambda n: checklist_inst(n, base)),
                      ("comp_stride", comp_stride)):
            with open(os.path.join(a.out_dir, v, s + ".json"), "w") as f:
                json.dump(fn(nodes), f, indent=1)
    json.dump(allnodes, open(os.path.join(a.out_dir, "nodes.json"), "w"), indent=1)
    print(f"{len(systems)} systems -> {a.out_dir}")


if __name__ == "__main__":
    main()
