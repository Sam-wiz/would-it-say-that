# Search for further post-cutoff CNCF threat models (checked 2026-12-07)

Source: cncf/toc `projects/*/security-assessment/` (cncf/tag-security moved its assessments there; its last
assessment commit is 2025-12-04). Security-assessment PRs merged after the generators' cutoffs (September 2026):

| Project | PR | Merged | Expert threat list? |
|---|---|---|---|
| Higress | #2268 | 2026-09-25 | Yes, used as the post-cutoff case (10 threats) |
| Kyverno | #2208 | 2026-09-21 | Links ControlPlane's threat model, published 2026-07-29 (before the cutoffs); no list in the assessment |
| Cozystack | #2306 | 2026-09-23 | No threat section |
| ORAS | #2240 | 2026-10-02 | No threat section (opened 2026-07-11) |
| KubeVirt | #2310 | 2026-11-30 | Hardening recommendations, not a threat list |

No further post-cutoff project with an expert threat list was available, so Higress remains n = 1.
