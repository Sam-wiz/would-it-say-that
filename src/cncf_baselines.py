"""Cloud-native (CNCF) model-free baselines, the CNCF counterparts of the ACSE-Eval checklist and templates.

  TM_DATASET=cncf python3 src/cncf_baselines.py extract      # component names from the architecture text (LLM, names only)
  TM_DATASET=cncf python3 src/cncf_baselines.py build        # write the three baseline rows under runs_cncf/gen
  TM_DATASET=cncf python3 src/run.py judge --glob 'none/generic/fixed_cn/*.json,diagram/template/cn_*/*.json' ...

Rows:
  none/generic/fixed_cn      20 fixed cloud-native threats, the same for every project (cf. the AWS-flavoured checklist)
  diagram/template/cn_inst   the same 20 items, each naming the project's components of the matching kind
  diagram/template/cn_stride canned STRIDE threats attached to each component by kind, round-robin, capped at 20

The checklist and templates were written once from general cloud-native guidance (Kubernetes RBAC, admission,
supply chain, multi-tenancy and so on), not tuned on the gold lists. The authors had read the CNCF gold lists
earlier while checking their transcription, so the lists are not fully blind. The only model call is the
component extraction: it sees the architecture-only input (the same text the models get) and returns component
names and one of the kinds below, never threats.
"""
import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import judge as J  # noqa: E402
from data import ROOT, load  # noqa: E402
from generate import parse_json  # noqa: E402
from llm import Router  # noqa: E402
from run import RUNS, pmap  # noqa: E402

EXTRACTOR = "nvidia:moonshotai/kimi-k3.1-pro"  # router name: keeps its colon
COMP_DIR = ROOT / "data" / "cncf" / "components"
KINDS = ["api_server", "controller", "agent", "datastore", "webhook", "gateway", "client", "ui", "plugin",
         "secret_store", "build_release", "config", "external"]
KIND_DOC = {"api_server": "API server or RPC/HTTP endpoint the project exposes",
            "controller": "controller, operator, scheduler or other control-plane process",
            "agent": "per-node agent, daemon, sidecar or data-plane worker",
            "datastore": "database, volume, log, cache, object or key-value storage, replicated data",
            "webhook": "admission, conversion or validating/mutating webhook",
            "gateway": "proxy, gateway, load balancer, message broker or network path",
            "client": "client library, SDK or CLI",
            "ui": "dashboard, browser extension or other user interface",
            "plugin": "plugin, extension, filter, rule or policy engine that runs user-supplied logic",
            "secret_store": "secrets, keys, certificates, tokens or credential stores",
            "build_release": "source repository, CI pipeline, release artefacts, images or charts",
            "config": "configuration files, custom resources (CRDs) or policies",
            "external": "external system the project integrates with (cloud provider, Kubernetes API, etc.)"}

PROMPT = """Below is the architecture section of an open-source cloud-native project's documentation.
List the project's components and the external systems it talks to, as they are named in the text.
Do not list threats, weaknesses or mitigations. For each component give its name as written and one kind from:
{kinds}

Respond with JSON only: {{"components": [{{"name": "...", "kind": "..."}}]}}. At most 25 components.

{text}"""

# (name, kinds it applies to, description, STRIDE)
CHECKLIST = [
    ("Overly permissive RBAC and service-account permissions", ["controller", "agent", "api_server"], "ClusterRoles, RoleBindings or service accounts grant more than needed, so a compromised pod or user can read or change unrelated cluster resources.", ["Elevation of Privilege"]),
    ("Stolen or replayed service-account and API tokens", ["controller", "agent", "client"], "Long-lived or broadly scoped tokens mounted into pods or held by clients are stolen and used to impersonate the component.", ["Spoofing"]),
    ("Admission or validation bypass", ["webhook", "plugin"], "Webhooks or policy checks fail open, can be skipped or mis-evaluate input, letting non-compliant objects into the cluster.", ["Tampering", "Elevation of Privilege"]),
    ("Unauthenticated or unencrypted traffic between components", ["api_server", "gateway", "agent"], "Internal gRPC or HTTP links lack mutual TLS or authentication, so an attacker on the network can read, inject or replay traffic.", ["Spoofing", "Information Disclosure", "Tampering"]),
    ("Secrets stored or exposed in plaintext", ["secret_store", "config", "datastore"], "Secrets sit unencrypted in etcd, ConfigMaps, environment variables or files and are read by anyone with access to them.", ["Information Disclosure"]),
    ("Privileged containers and container escape", ["agent", "controller"], "Pods run privileged, with host mounts or extra capabilities, so a compromised container takes over the node.", ["Elevation of Privilege"]),
    ("Vulnerable dependencies or base images", ["build_release", "agent", "controller"], "Released images and binaries ship libraries with known vulnerabilities that attackers exploit remotely.", ["Elevation of Privilege"]),
    ("Compromised build, release or image supply chain", ["build_release"], "A compromised repository, CI workflow or registry account publishes malicious images, charts or binaries that users deploy.", ["Tampering", "Elevation of Privilege"]),
    ("Insecure default configuration", ["config", "api_server"], "Authentication, TLS or authorization is off by default, or debug and admin endpoints are enabled, and users deploy the defaults.", ["Elevation of Privilege", "Information Disclosure"]),
    ("Resource exhaustion by crafted or excessive requests", ["api_server", "gateway", "controller"], "Large, frequent or expensive requests, objects or messages exhaust CPU, memory, connections or queues and stop the service.", ["Denial of Service"]),
    ("Weak multi-tenant isolation", ["api_server", "datastore", "controller"], "Tenant or namespace boundaries are enforced inconsistently, so one tenant reads or changes another tenant's data or workloads.", ["Information Disclosure", "Elevation of Privilege"]),
    ("Insufficient audit logging", ["api_server", "controller"], "Security-relevant actions are not logged or logs can be altered, so misuse goes undetected and cannot be attributed.", ["Repudiation"]),
    ("Sensitive data in logs, metrics or traces", ["agent", "controller", "api_server"], "Tokens, credentials or user data are written to logs, metrics labels or traces readable by operators or log pipelines.", ["Information Disclosure"]),
    ("Exposed management, metrics or debug ports", ["api_server", "agent", "gateway"], "Admin, profiling or metrics endpoints are reachable without authentication or network policy.", ["Information Disclosure", "Elevation of Privilege"]),
    ("Malicious or malformed custom resources", ["config", "controller"], "A user allowed to create custom resources or configuration crafts values that the controller trusts, causing unintended actions.", ["Tampering", "Elevation of Privilege"]),
    ("Weak certificate and key management", ["secret_store", "api_server"], "Certificates are self-signed, not validated, not rotated or have private keys stored insecurely.", ["Spoofing", "Information Disclosure"]),
    ("Node or agent compromise leading to cluster compromise", ["agent"], "An attacker who controls one node or agent uses its credentials to reach the control plane or other nodes.", ["Elevation of Privilege"]),
    ("Data corruption or loss in storage and replication", ["datastore"], "Bugs, partial failures or a malicious replica corrupt stored or replicated data, or backups cannot restore it.", ["Tampering", "Denial of Service"]),
    ("Untrusted plugins, extensions or parsers", ["plugin", "ui", "client"], "User-supplied plugins, scripts or input parsed by the project run with its privileges or exploit parser bugs.", ["Elevation of Privilege", "Tampering"]),
    ("Abuse of external integrations and credentials", ["external", "secret_store"], "Credentials for cloud providers or external services are over-scoped, or requests to external endpoints can be redirected (SSRF).", ["Elevation of Privilege", "Information Disclosure"]),
]

STRIDE_BY_KIND = {
    "api_server": [("Unauthenticated access to {c}", "{c} accepts requests without strong authentication, so an attacker calls its operations as another user.", ["Spoofing"]),
                   ("Request flooding of {c}", "{c} has no rate or size limits, so crafted or excessive requests exhaust it.", ["Denial of Service"]),
                   ("Missing authorization checks in {c}", "{c} does not check that the caller may perform the operation on the target object.", ["Elevation of Privilege"])],
    "controller": [("Over-privileged service account of {c}", "{c} runs with broad cluster permissions, so compromising it gives control of the cluster.", ["Elevation of Privilege"]),
                   ("Tampered input objects drive {c}", "{c} trusts fields of objects it watches, so a user who can write them makes it take unintended actions.", ["Tampering"])],
    "agent": [("Compromise of {c} on a node", "{c} runs privileged on each node; a compromised container or node uses it to reach other nodes or the control plane.", ["Elevation of Privilege"]),
              ("Spoofed {c}", "Another process registers or connects as {c} because its identity is not verified.", ["Spoofing"])],
    "datastore": [("Unencrypted or over-exposed data in {c}", "{c} stores data without encryption or with broad access, so anyone with storage or network access reads it.", ["Information Disclosure"]),
                  ("Corruption or tampering of {c}", "Data in {c} can be modified or corrupted without detection.", ["Tampering"])],
    "webhook": [("Bypass or failure-open of {c}", "{c} fails open or can be skipped, so objects it should reject are admitted.", ["Tampering", "Elevation of Privilege"]),
                ("Denial of service through {c}", "Slow or unavailable {c} blocks API requests that depend on it.", ["Denial of Service"])],
    "gateway": [("Traffic interception through {c}", "Traffic through {c} is not encrypted or authenticated end to end, so it can be read or modified.", ["Information Disclosure", "Tampering"]),
                ("Resource exhaustion of {c}", "{c} can be overloaded by connection or message floods.", ["Denial of Service"])],
    "client": [("Credential leakage from {c}", "{c} stores or logs credentials insecurely, letting them be reused by an attacker.", ["Information Disclosure", "Spoofing"])],
    "ui": [("Injection through {c}", "{c} renders untrusted content without sanitisation, enabling script injection or data theft.", ["Tampering", "Information Disclosure"])],
    "plugin": [("Malicious logic run by {c}", "{c} runs user-supplied logic with the host's privileges, so a malicious plugin or rule takes control.", ["Elevation of Privilege"]),
               ("Malformed input to {c}", "Crafted input crashes or misleads {c}, disabling enforcement.", ["Denial of Service", "Tampering"])],
    "secret_store": [("Exposure of {c}", "{c} is readable by more principals than need it, or copied in plaintext to other places.", ["Information Disclosure"]),
                     ("Stale or unrotated {c}", "{c} is long-lived and not rotated, so a single leak gives lasting access.", ["Spoofing"])],
    "build_release": [("Compromise of {c}", "An attacker with access to {c} inserts malicious code or artefacts that users deploy.", ["Tampering", "Elevation of Privilege"])],
    "config": [("Insecure or tampered {c}", "{c} ships insecure defaults or can be modified by users who should not change it.", ["Tampering", "Elevation of Privilege"])],
    "external": [("Over-scoped credentials for {c}", "Credentials the project holds for {c} grant more access than needed and are a high-value target.", ["Elevation of Privilege"]),
                 ("Spoofed or untrusted responses from {c}", "Responses from {c} are trusted without validation, so a compromised or spoofed endpoint feeds bad data.", ["Spoofing", "Tampering"])],
}
ORDER = ["api_server", "webhook", "gateway", "controller", "agent", "datastore", "secret_store", "plugin",
         "config", "build_release", "external", "client", "ui"]  # entry points first, as in comp_stride


def cmd_extract(a):
    client, sc = Router(), load()
    COMP_DIR.mkdir(parents=True, exist_ok=True)
    kinds = "\n".join(f"- {k}: {d}" for k, d in KIND_DOC.items())

    def one(s):
        out = COMP_DIR / f"{s}.json"
        if out.exists():
            return
        text = sc[s].system_text("diagram")
        r = client.chat(EXTRACTOR, [{"role": "user", "content": PROMPT.format(kinds=kinds, text=text)}],
                        max_tokens=4000, **J.NO_THINK)
        comps = [c for c in parse_json(r["text"])["components"] if c.get("kind") in KINDS and c.get("name")]
        out.write_text(json.dumps({"system": s, "extractor": EXTRACTOR, "components": comps}, indent=1))
        print(f"[extract] {s}: {len(comps)} components", flush=True)

    pmap(one, sorted(sc), a.workers)


def write(rel, s, threats):
    out = RUNS / "gen" / rel / f"{s}.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps({"system": s, "setup": rel.split("/")[1], "input": rel.split("/")[0],
                               "model": rel.split("/")[2], "threats": threats, "trace": []}, indent=1))


def cmd_build(a):
    for s in sorted(load()):
        comps = json.loads((COMP_DIR / f"{s}.json").read_text())["components"]
        by_kind = {k: [c["name"] for c in comps if c["kind"] == k] for k in KINDS}
        write("none/generic/fixed_cn", s, [{"name": n, "components": [k.replace("_", " ") for k in ks],
                                             "description": d, "stride": st} for n, ks, d, st in CHECKLIST])
        inst = []
        for n, ks, d, st in CHECKLIST:
            names = list(dict.fromkeys(c for k in ks for c in by_kind[k]))[:6]
            inst.append({"name": n, "components": names or [k.replace("_", " ") for k in ks],
                         "description": d + (f" Applies to: {', '.join(names)}." if names else ""), "stride": st})
        write("diagram/template/cn_inst", s, inst)
        queues = [[(t, c) for t in STRIDE_BY_KIND[k]] for k in ORDER for c in by_kind[k]]
        stride, i = [], 0
        while len(stride) < 20 and any(queues):  # round-robin over components: first template of each, then second
            for q in queues:
                if i < len(q) and len(stride) < 20:
                    (n, d, st), c = q[i]
                    stride.append({"name": n.format(c=c), "components": [c], "description": d.format(c=c), "stride": st})
            i += 1
            if all(i >= len(q) for q in queues):
                break
        write("diagram/template/cn_stride", s, stride)
        print(f"[build] {s}: {len(comps)} comps, inst named {sum('Applies to' in t['description'] for t in inst)}/20, "
              f"stride {len(stride)}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["extract", "build"])
    ap.add_argument("--workers", type=int, default=2)
    a = ap.parse_args()
    {"extract": cmd_extract, "build": cmd_build}[a.cmd](a)
