
# Second judge (Kimi K3.1 Pro)

## strict_v2

| Row | n | own | share | Δspec vs checklist_inst | Δspec vs comp_stride | Δspec vs fixed | beyond | union |
|---|---|---|---|---|---|---|---|---|
| Claude Sonnet 5 (Claude Code) | 100 | 0.73 | 0.77 | +0.24 [+0.16, +0.32] | +0.22 [+0.17, +0.28] | +0.57 [+0.49, +0.66] | 0.18 | 0.67 |
| Claude Haiku 4.5 (Claude Code) | 100 | 0.70 | 0.74 | +0.19 [+0.11, +0.27] | +0.18 [+0.11, +0.24] | +0.53 [+0.44, +0.62] | 0.16 | 0.67 |
| GPT-6.1 Sol (Codex) | 100 | 0.66 | 0.86 | +0.24 [+0.17, +0.31] | +0.22 [+0.17, +0.28] | +0.57 [+0.48, +0.66] | 0.17 | 0.67 |
| Gemini 4 Neon (Antigravity) | 100 | 0.74 | 0.78 | +0.25 [+0.18, +0.33] | +0.24 [+0.18, +0.29] | +0.59 [+0.50, +0.67] | 0.19 | 0.67 |
| Gemini 4 Carbon (Antigravity) | 100 | 0.72 | 0.79 | +0.24 [+0.17, +0.31] | +0.22 [+0.16, +0.28] | +0.57 [+0.48, +0.66] | 0.19 | 0.67 |
| Gemini 4 Argon (Antigravity) | 100 | 0.73 | 0.81 | +0.25 [+0.18, +0.33] | +0.24 [+0.18, +0.30] | +0.59 [+0.49, +0.68] | 0.19 | 0.67 |
| fixed | 100 | 0.51 | -0.01 | | | | | |
| checklist_inst | 100 | 0.48 | 0.68 | | | | | |
| comp_stride | 100 | 0.43 | 0.80 | | | | | |

comp_stride unique coverage (not fixed, not checklist_inst): 0.08 [+0.06, +0.10]

Pilot (20 systems), nine models:
  shares 0.68-0.80; templates' shares: comp_stride 0.70, checklist_inst 0.68
  Δspec vs comp_stride +0.13 to +0.28 (CIs above zero: 9/9)
  Δspec vs checklist_inst +0.10 to +0.25 (CIs including zero: 2/9)
  beyond 0.11-0.17; baseline union 0.71-0.71

specificity@k, pilot: models 0.21-0.39; comp_stride shipped 0.16, random orders mean 0.15 (20 seeds, 0.12-0.21), STRIDE-frequency 0.17, oracle 0.40

## lenient

| Row | n | own | share | Δspec vs checklist_inst | Δspec vs comp_stride | Δspec vs fixed | beyond | union |
|---|---|---|---|---|---|---|---|---|
| Claude Sonnet 5 (Claude Code) | 100 | 0.89 | 0.23 | +0.19 [+0.14, +0.25] | -0.01 [-0.06, +0.04] | +0.20 [+0.15, +0.26] | 0.06 | 0.89 |
| Claude Haiku 4.5 (Claude Code) | 100 | 0.87 | 0.26 | +0.21 [+0.16, +0.27] | +0.01 [-0.04, +0.06] | +0.22 [+0.17, +0.28] | 0.05 | 0.89 |
| GPT-6.1 Sol (Codex) | 100 | 0.85 | 0.26 | +0.21 [+0.15, +0.27] | +0.01 [-0.05, +0.06] | +0.22 [+0.16, +0.28] | 0.07 | 0.89 |
| Gemini 4 Neon (Antigravity) | 100 | 0.90 | 0.26 | +0.22 [+0.17, +0.28] | +0.02 [-0.03, +0.08] | +0.24 [+0.18, +0.29] | 0.07 | 0.89 |
| Gemini 4 Carbon (Antigravity) | 100 | 0.87 | 0.27 | +0.23 [+0.17, +0.28] | +0.02 [-0.03, +0.08] | +0.24 [+0.18, +0.30] | 0.06 | 0.89 |
| Gemini 4 Argon (Antigravity) | 100 | 0.90 | 0.25 | +0.22 [+0.16, +0.27] | +0.02 [-0.04, +0.07] | +0.23 [+0.17, +0.29] | 0.08 | 0.89 |
| fixed | 100 | 0.85 | 0.00 | | | | | |
| checklist_inst | 100 | 0.85 | 0.01 | | | | | |
| comp_stride | 100 | 0.70 | 0.31 | | | | | |

comp_stride unique coverage (not fixed, not checklist_inst): 0.02 [+0.01, +0.03]

Pilot (20 systems), nine models:
  shares 0.12-0.34; templates' shares: comp_stride 0.13, checklist_inst 0.02
  Δspec vs comp_stride +0.01 to +0.17 (CIs above zero: 1/9)
  Δspec vs checklist_inst +0.09 to +0.25 (CIs including zero: 0/9)
  beyond 0.03-0.05; baseline union 0.91-0.91

# GPT-5.4 mini, direct API

## strict_v2

| Row | n | own | share | Δspec vs checklist_inst | Δspec vs comp_stride | Δspec vs fixed | beyond | union |
|---|---|---|---|---|---|---|---|---|
| Claude Sonnet 5 (Claude Code) | 100 | 0.70 | 0.69 | +0.27 [+0.20, +0.35] | +0.18 [+0.12, +0.24] | +0.48 [+0.40, +0.56] | 0.17 | 0.68 |
| Claude Haiku 4.5 (Claude Code) | 100 | 0.65 | 0.64 | +0.20 [+0.13, +0.27] | +0.11 [+0.05, +0.17] | +0.41 [+0.34, +0.48] | 0.13 | 0.68 |
| GPT-6.1 Sol (Codex) | 100 | 0.63 | 0.75 | +0.27 [+0.19, +0.34] | +0.17 [+0.11, +0.23] | +0.47 [+0.39, +0.55] | 0.15 | 0.68 |
| Gemini 4 Neon (Antigravity) | 100 | 0.71 | 0.72 | +0.30 [+0.23, +0.37] | +0.21 [+0.15, +0.27] | +0.51 [+0.43, +0.58] | 0.15 | 0.68 |
| Gemini 4 Carbon (Antigravity) | 100 | 0.65 | 0.75 | +0.28 [+0.21, +0.36] | +0.19 [+0.13, +0.25] | +0.49 [+0.41, +0.57] | 0.16 | 0.68 |
| Gemini 4 Argon (Antigravity) | 100 | 0.71 | 0.72 | +0.30 [+0.23, +0.37] | +0.21 [+0.14, +0.28] | +0.51 [+0.43, +0.59] | 0.18 | 0.68 |
| fixed | 100 | 0.55 | 0.00 | | | | | |
| checklist_inst | 100 | 0.45 | 0.46 | | | | | |
| comp_stride | 100 | 0.45 | 0.66 | | | | | |

comp_stride unique coverage (not fixed, not checklist_inst): 0.08 [+0.06, +0.10]

Pilot (20 systems), nine models:
  shares 0.59-0.77; templates' shares: comp_stride 0.61, checklist_inst 0.58
  Δspec vs comp_stride +0.13 to +0.25 (CIs above zero: 9/9)
  Δspec vs checklist_inst +0.13 to +0.24 (CIs including zero: 3/9)
  beyond 0.12-0.19; baseline union 0.68-0.68

specificity@k, pilot: models 0.20-0.39; comp_stride shipped 0.16, random orders mean 0.11 (20 seeds, 0.06-0.17), STRIDE-frequency 0.17, oracle 0.37

## lenient

| Row | n | own | share | Δspec vs checklist_inst | Δspec vs comp_stride | Δspec vs fixed | beyond | union |
|---|---|---|---|---|---|---|---|---|
| Claude Sonnet 5 (Claude Code) | 100 | 0.85 | 0.49 | +0.35 [+0.29, +0.42] | +0.19 [+0.14, +0.25] | +0.41 [+0.34, +0.48] | 0.07 | 0.88 |
| Claude Haiku 4.5 (Claude Code) | 100 | 0.81 | 0.45 | +0.30 [+0.24, +0.36] | +0.14 [+0.09, +0.20] | +0.36 [+0.30, +0.43] | 0.05 | 0.88 |
| GPT-6.1 Sol (Codex) | 100 | 0.76 | 0.47 | +0.30 [+0.23, +0.36] | +0.14 [+0.08, +0.20] | +0.36 [+0.29, +0.43] | 0.07 | 0.88 |
| Gemini 4 Neon (Antigravity) | 100 | 0.86 | 0.49 | +0.36 [+0.29, +0.43] | +0.20 [+0.14, +0.27] | +0.42 [+0.35, +0.50] | 0.08 | 0.88 |
| Gemini 4 Carbon (Antigravity) | 100 | 0.80 | 0.49 | +0.33 [+0.27, +0.40] | +0.17 [+0.11, +0.23] | +0.39 [+0.33, +0.46] | 0.07 | 0.88 |
| Gemini 4 Argon (Antigravity) | 100 | 0.85 | 0.51 | +0.37 [+0.30, +0.44] | +0.21 [+0.15, +0.27] | +0.43 [+0.36, +0.50] | 0.08 | 0.88 |
| fixed | 100 | 0.84 | 0.00 | | | | | |
| checklist_inst | 100 | 0.78 | 0.08 | | | | | |
| comp_stride | 100 | 0.60 | 0.37 | | | | | |

comp_stride unique coverage (not fixed, not checklist_inst): 0.03 [+0.02, +0.04]

Pilot (20 systems), nine models:
  shares 0.30-0.50; templates' shares: comp_stride 0.17, checklist_inst 0.04
  Δspec vs comp_stride +0.14 to +0.29 (CIs above zero: 9/9)
  Δspec vs checklist_inst +0.21 to +0.36 (CIs including zero: 0/9)
  beyond 0.03-0.07; baseline union 0.88-0.88
