"""Hand-written per-service threat library (model-free baseline B3), 7 Dec 2026.

  python3 src/service_library.py   # -> runs/gen/diagram/baseline/service_lib/<system>.json

One to five service-specific threats for each diagram category (25 categories, 94 threats) (data/acse_nodes.json), written once from
general AWS security guidance. Not tuned on expert lists; but the authors had seen individual expert threats
while labelling pairs for paper 1, so it is not a fully blind library (disclosed in the paper).
For a system: for each category present, retarget the category's threats to up to 3 of its nodes; order by
(number of nodes of that category in the diagram, descending), round-robin over each category's threats in
library order; cap 20. Unlike the B1 library this is not mined from other systems' lists.
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from run import RUNS, systems  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
NODES = json.loads((ROOT / "data" / "acse_nodes.json").read_text())
CAP = 20

# category -> [(name, description, STRIDE)]; "{c}" is replaced by the node label(s)
LIB = {
    "fn": [
        ("Over-privileged execution role on {c}", "The function's IAM role grants more than it needs, so code injection or a compromised dependency in the function reaches unrelated resources.", ["Elevation of Privilege"]),
        ("Event-data injection into {c}", "Untrusted fields in the triggering event (S3 keys, queue bodies, API parameters) reach shell, SQL or deserialisation sinks inside the function.", ["Tampering", "Elevation of Privilege"]),
        ("Secrets in {c} environment variables or logs", "Credentials stored in environment variables or printed to logs are readable by anyone with configuration or log access.", ["Information Disclosure"]),
        ("Concurrency exhaustion and cost abuse on {c}", "Flooding the trigger exhausts account concurrency or runs up cost, starving other functions.", ["Denial of Service"]),
        ("Vulnerable dependency or layer in {c}", "A compromised or outdated package or shared layer executes with the function's permissions.", ["Tampering", "Elevation of Privilege"]),
    ],
    "s3": [
        ("Public or cross-account access to bucket {c}", "A permissive bucket policy or ACL, or disabled public-access block, exposes objects to the internet or another account.", ["Information Disclosure"]),
        ("Object tampering or deletion in {c}", "A principal with write access overwrites or deletes objects; without versioning and object lock the loss is unrecoverable.", ["Tampering"]),
        ("Unencrypted or weakly keyed objects in {c}", "Objects stored without SSE-KMS, or under a key many principals can use, defeat encryption at rest.", ["Information Disclosure"]),
        ("Pre-signed URL leakage from {c}", "Long-lived pre-signed URLs shared in logs, referrers or emails grant bearer access to objects.", ["Information Disclosure", "Spoofing"]),
        ("Malicious upload into {c} processed downstream", "Uploaded files trigger processing that parses untrusted content (malware, zip bombs, crafted documents).", ["Tampering", "Denial of Service"]),
    ],
    "db": [
        ("Injection or unauthorised query against {c}", "Application-built queries or weak table and row-level permissions let attackers read or change other users' records.", ["Information Disclosure", "Tampering"]),
        ("Unencrypted data or backups in {c}", "Storage, snapshots or replicas without encryption or with shareable snapshots leak data to whoever obtains them.", ["Information Disclosure"]),
        ("Network exposure of {c}", "A publicly reachable endpoint or permissive security group lets attackers brute-force or exploit the data store directly.", ["Elevation of Privilege", "Information Disclosure"]),
        ("Hot-key or capacity exhaustion on {c}", "Skewed or expensive access patterns throttle the store and make dependent services unavailable.", ["Denial of Service"]),
        ("Overbroad data-plane IAM on {c}", "Roles allowing scans or all-table access let a single compromised component dump the whole store.", ["Elevation of Privilege"]),
    ],
    "queue": [
        ("Message injection or forgery on {c}", "A principal allowed to publish injects crafted messages that downstream consumers trust and act on.", ["Spoofing", "Tampering"]),
        ("Unauthorised subscription or consumption of {c}", "A permissive topic or queue policy lets an attacker subscribe or receive messages containing sensitive data.", ["Information Disclosure"]),
        ("Poison message or replay against {c} consumers", "Malformed or replayed messages crash consumers or cause duplicate side effects; without a dead-letter queue the failure repeats.", ["Denial of Service", "Tampering"]),
        ("Unencrypted payloads in {c}", "Sensitive data in messages or streams without encryption is readable by anyone with read access or via logs.", ["Information Disclosure"]),
        ("Workflow state tampering in {c}", "Altering execution input or state in an orchestration lets an attacker skip checks or run steps out of order.", ["Tampering", "Elevation of Privilege"]),
    ],
    "api": [
        ("Missing or weak authentication on {c}", "Routes without authorisers, or with API keys as the only control, let unauthenticated callers invoke backend logic.", ["Spoofing"]),
        ("Broken object-level authorisation behind {c}", "Callers change an identifier to read or modify another user's resources because the backend does not check ownership.", ["Elevation of Privilege", "Information Disclosure"]),
        ("Request flooding and cost abuse of {c}", "Without throttling, quotas or a WAF, attackers exhaust backend capacity or run up usage cost.", ["Denial of Service"]),
        ("Injection through {c} payloads", "Request bodies, headers and query strings reach queries, commands or templates unvalidated.", ["Tampering", "Elevation of Privilege"]),
        ("Overly permissive CORS or verbose errors on {c}", "Wildcard origins and stack traces expose data to hostile pages and reveal internals.", ["Information Disclosure"]),
    ],
    "iam": [
        ("Wildcard permissions in {c}", "Policies with action or resource wildcards let any principal assuming the role reach services and data far beyond its purpose.", ["Elevation of Privilege"]),
        ("Role-assumption abuse via {c}", "A loose trust policy lets another account, service or user assume the role and pivot.", ["Elevation of Privilege", "Spoofing"]),
        ("Long-lived credentials tied to {c}", "Static access keys leak through code, logs or laptops and keep working until rotated.", ["Spoofing", "Information Disclosure"]),
        ("Privilege escalation through policy edit rights on {c}", "A principal allowed to attach or edit policies grants itself administrator access.", ["Elevation of Privilege"]),
    ],
    "kms": [
        ("Key policy too broad on {c}", "Many principals can decrypt or administer the key, so encryption no longer separates duties.", ["Elevation of Privilege", "Information Disclosure"]),
        ("Key deletion or disablement of {c}", "Scheduling deletion or disabling the key makes encrypted data permanently unreadable.", ["Denial of Service", "Tampering"]),
        ("Missing encryption context or grant abuse on {c}", "Grants and missing context checks let a service decrypt data meant for another workload.", ["Elevation of Privilege"]),
        ("Missing rotation for {c}", "Keys never rotated enlarge the impact window of a key compromise.", ["Information Disclosure"]),
    ],
    "secrets": [
        ("Overbroad read access to {c}", "Roles able to read every secret or parameter turn any compromised workload into a credential store dump.", ["Information Disclosure", "Elevation of Privilege"]),
        ("Plaintext or unrotated secrets in {c}", "Secrets stored as plain parameters or never rotated stay valid after exposure.", ["Information Disclosure"]),
        ("Secret value leaked via logs or config from {c}", "Applications log or inject retrieved secrets into environment, traces or error messages.", ["Information Disclosure"]),
        ("Tampering with stored values in {c}", "Write access to parameters changes endpoints, flags or credentials the system consumes, redirecting traffic or disabling controls.", ["Tampering"]),
    ],
    "logging": [
        ("Log tampering or deletion in {c}", "An attacker with write or delete access erases or alters records of their activity.", ["Repudiation", "Tampering"]),
        ("Sensitive data written to {c}", "Tokens, personal data or secrets in logs are readable by everyone with log access.", ["Information Disclosure"]),
        ("Monitoring gaps in {c}", "Missing alarms, disabled trails or unmonitored regions let malicious activity run undetected.", ["Repudiation"]),
        ("Event-rule manipulation in {c}", "Altering rules or alarms suppresses or redirects the alerts and automation that respond to incidents.", ["Tampering", "Denial of Service"]),
    ],
    "edge": [
        ("Origin bypass around {c}", "The origin or backend is directly reachable, so attackers skip the edge protections and rate limits.", ["Elevation of Privilege", "Denial of Service"]),
        ("TLS misconfiguration or downgrade at {c}", "Weak protocols, missing HTTPS enforcement or unvalidated certificates allow interception.", ["Information Disclosure", "Tampering"]),
        ("Cache poisoning or sensitive caching at {c}", "Unkeyed inputs poison cached responses, or private responses are cached and served to others.", ["Tampering", "Information Disclosure"]),
        ("Volumetric attack on {c}", "Floods saturate the load balancer or distribution and its targets.", ["Denial of Service"]),
    ],
    "container": [
        ("Vulnerable or malicious image in {c}", "Unscanned or unpinned base images and registry tampering put attacker code into running tasks.", ["Tampering", "Elevation of Privilege"]),
        ("Container escape or over-privileged task role on {c}", "Privileged containers or broad task roles let a compromised workload reach the host or other services.", ["Elevation of Privilege"]),
        ("Registry exposure of {c}", "Permissive repository policies let others pull proprietary images or push replacements.", ["Information Disclosure", "Tampering"]),
        ("Exposed orchestration control plane of {c}", "Public or weakly authenticated cluster endpoints and service-account tokens allow cluster takeover.", ["Elevation of Privilege", "Spoofing"]),
    ],
    "vm": [
        ("Instance metadata credential theft on {c}", "SSRF or a compromised process reads instance-role credentials from the metadata service.", ["Information Disclosure", "Elevation of Privilege"]),
        ("Unpatched OS or image on {c}", "Outdated AMIs and packages carry known exploits for remote code execution.", ["Elevation of Privilege"]),
        ("Exposed management ports on {c}", "SSH or RDP reachable from the internet or broad CIDRs invites brute force and exploitation.", ["Spoofing", "Elevation of Privilege"]),
        ("Over-privileged instance profile on {c}", "A broad instance role turns any host compromise into account-wide access.", ["Elevation of Privilege"]),
    ],
    "vpc": [
        ("Overly permissive security groups or NACLs in {c}", "Broad ingress rules expose internal services and allow lateral movement.", ["Elevation of Privilege", "Information Disclosure"]),
        ("Missing egress control through {c}", "Unrestricted outbound paths let compromised workloads exfiltrate data or reach command servers.", ["Information Disclosure"]),
        ("Flat network or missing segmentation in {c}", "Without isolation between tiers and accounts, one breach reaches the data tier.", ["Elevation of Privilege"]),
        ("Endpoint or route misconfiguration at {c}", "Open endpoint policies or wrong routes send private traffic over the internet or to the wrong account.", ["Information Disclosure", "Tampering"]),
    ],
    "waf": [
        ("Rule gaps or bypass of {c}", "Managed rules in count mode, missing body inspection or encoding tricks let attacks pass the filter.", ["Elevation of Privilege", "Tampering"]),
        ("Protection not attached to every entry point behind {c}", "Some distributions or load balancers lack the web ACL, leaving unprotected paths.", ["Denial of Service", "Elevation of Privilege"]),
        ("Rate-limit evasion against {c}", "Distributed sources or header spoofing defeat per-IP limits.", ["Denial of Service", "Spoofing"]),
    ],
    "auth": [
        ("Credential stuffing and weak authentication at {c}", "Missing MFA, weak password policy or no lockout lets attackers take over accounts.", ["Spoofing"]),
        ("Token theft or misuse through {c}", "Long-lived or poorly validated tokens, open redirect URIs and weak audience checks allow replay and impersonation.", ["Spoofing", "Elevation of Privilege"]),
        ("Self-registration and attribute tampering in {c}", "Users set privileged attributes or groups during sign-up or profile updates.", ["Elevation of Privilege", "Tampering"]),
        ("User-enumeration via {c}", "Distinct error responses reveal which accounts exist.", ["Information Disclosure"]),
    ],
    "ml": [
        ("Training-data poisoning of {c}", "Tampered or attacker-supplied training data alters model behaviour or plants backdoors.", ["Tampering"]),
        ("Model artefact theft or tampering at {c}", "Weak access to model storage lets attackers copy or replace weights and containers.", ["Information Disclosure", "Tampering"]),
        ("Prompt or input manipulation against {c}", "Crafted inputs make the model leak data, bypass controls or produce harmful output.", ["Tampering", "Information Disclosure"]),
        ("Over-privileged execution role for {c}", "Notebook and training roles with broad data access let any code run there reach production data.", ["Elevation of Privilege"]),
        ("Inference endpoint abuse of {c}", "Unauthenticated or unthrottled endpoints allow model extraction and cost exhaustion.", ["Denial of Service", "Information Disclosure"]),
    ],
    "data": [
        ("Overbroad data-lake access via {c}", "Catalogue and table permissions let analysts or jobs read sensitive columns they should not.", ["Information Disclosure", "Elevation of Privilege"]),
        ("Pipeline input tampering at {c}", "Altered source files or schemas flow through ETL and corrupt analytics or downstream decisions.", ["Tampering"]),
        ("Unencrypted data in {c} stores and results", "Query results, scratch space and exports are stored unencrypted or shared widely.", ["Information Disclosure"]),
        ("Public or unauthenticated access to {c}", "Dashboards, domains or clusters exposed to the internet leak data.", ["Information Disclosure", "Spoofing"]),
    ],
    "store": [
        ("Overly open file-system access to {c}", "Mount targets reachable from broad networks or permissive export rules expose files to other hosts.", ["Information Disclosure", "Elevation of Privilege"]),
        ("Unencrypted data and backups in {c}", "Shares and backups without encryption leak data when snapshots or media are obtained.", ["Information Disclosure"]),
        ("Ransomware or tampering on {c}", "A compromised client encrypts or modifies shared files that many workloads trust.", ["Tampering", "Denial of Service"]),
    ],
    "cicd": [
        ("Pipeline compromise through {c}", "Weak branch protection or a poisoned build step injects malicious code into artefacts.", ["Tampering", "Elevation of Privilege"]),
        ("Over-privileged build role in {c}", "Build roles with deployment and administrator rights let a malicious commit take over the environment.", ["Elevation of Privilege"]),
        ("Secret exposure in {c} logs and variables", "Credentials echoed in build logs or stored as plain variables leak to reviewers and forks.", ["Information Disclosure"]),
        ("Dependency confusion or unpinned inputs in {c}", "Build pulls attacker-controlled packages or images because versions are not pinned or verified.", ["Tampering"]),
    ],
    "mgmt": [
        ("Misuse of {c} administrative access", "Management services run commands or change infrastructure across accounts; a compromised principal inherits that reach.", ["Elevation of Privilege"]),
        ("Template or automation tampering in {c}", "Altered infrastructure templates or runbooks deploy insecure resources or run attacker commands.", ["Tampering", "Elevation of Privilege"]),
        ("Cross-account trust abuse through {c}", "Permissive organisation or delegated-admin trust lets one account affect others.", ["Elevation of Privilege", "Spoofing"]),
    ],
    "net": [
        ("DNS hijack or spoofing at {c}", "Unauthorised record changes or dangling records redirect users to attacker hosts.", ["Spoofing", "Tampering"]),
        ("Interception of hybrid connectivity through {c}", "Unencrypted or weakly authenticated VPN and private links expose traffic between sites.", ["Information Disclosure"]),
        ("Link or tunnel disruption at {c}", "Saturating or dropping the connection cuts access to on-premise or partner systems.", ["Denial of Service"]),
    ],
    "iot": [
        ("Device identity spoofing at {c}", "Stolen or shared device certificates let a rogue device impersonate a legitimate one.", ["Spoofing"]),
        ("Malicious telemetry injected through {c}", "Forged device messages poison rules and analytics or trigger downstream actions.", ["Tampering"]),
        ("Over-broad device policy on {c}", "Policies allowing wildcard topics let one device read or publish to others.", ["Elevation of Privilege", "Information Disclosure"]),
    ],
    "secmon": [
        ("Alert suppression through {c}", "An attacker disables detectors or suppresses findings so activity is not reported.", ["Repudiation", "Tampering"]),
        ("Over-trusted automation triggered by {c}", "Automatic remediation acts on forged or crafted findings and changes resources.", ["Tampering", "Elevation of Privilege"]),
    ],
    "certs": [
        ("Certificate misissuance or expiry with {c}", "Unvalidated domains or missed renewals cause outages or let attackers present valid certificates.", ["Spoofing", "Denial of Service"]),
    ],
    "backup": [
        ("Backup deletion or tampering through {c}", "Compromised administrators delete recovery points, removing the ability to restore.", ["Tampering", "Denial of Service"]),
        ("Unencrypted or widely shared backups in {c}", "Recovery points readable by broad principals expose a second copy of the data.", ["Information Disclosure"]),
    ],
}


def build(system: str):
    nodes = NODES[system]
    cats = {}
    for n in nodes:
        if n["category"] in LIB:
            cats.setdefault(n["category"], []).append(n["label"])
    order = sorted(cats, key=lambda c: (-len(cats[c]), c))
    out, depth = [], 0
    while len(out) < CAP and any(depth < len(LIB[c]) for c in order):
        for c in order:
            if depth < len(LIB[c]) and len(out) < CAP:
                name, desc, stride = LIB[c][depth]
                comp = cats[c][:3]
                out.append({"name": name.format(c=comp[0]), "components": comp, "description": desc,
                            "stride": stride})
        depth += 1
    return out


if __name__ == "__main__":
    n = 0
    for s in systems(100):
        out = RUNS / "gen" / "diagram" / "baseline" / "service_lib" / f"{s}.json"
        out.parent.mkdir(parents=True, exist_ok=True)
        th = build(s)
        out.write_text(json.dumps({"system": s, "setup": "baseline", "input": "diagram", "model": "service_lib",
                                   "threats": th, "trace": [], "meta": {"categories": sorted({c for t in th for c in []})}}, indent=1))
        n += 1
    print(n, "systems written")
