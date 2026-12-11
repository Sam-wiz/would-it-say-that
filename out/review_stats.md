## H3 as a paired contrast: change in random-swap coverage vs single prompt (strict; > 0 supports H3)

| Judge | Generator | Setup | n | Δown | Δswap = Δown − Δspec | [95% CI] |
|---|---|---|---|---|---|---|
| primary GPT-5.4 mini | droid__claude-haiku-4-5-20251001 | planner | 20 | -0.125 | -0.028 | [-0.105, +0.040] |
| primary GPT-5.4 mini | droid__claude-sonnet-5 | planner | 20 | -0.014 | -0.033 | [-0.103, +0.035] |
| primary GPT-5.4 mini | droid__claude-sonnet-5 | critic | 20 | -0.081 | -0.123 | [-0.191, -0.058] |
| primary GPT-5.4 mini | droid__deepseek-v4.1-flash | planner | 20 | -0.053 | +0.005 | [-0.083, +0.085] |
| primary GPT-5.4 mini | droid__gemini-3.1-pro-preview | planner | 20 | -0.039 | +0.008 | [-0.040, +0.060] |
| primary GPT-5.4 mini | droid__gemini-3.1-pro-preview | critic | 17 | -0.161 | -0.082 | [-0.126, -0.041] |
| primary GPT-5.4 mini | droid__glm-5.3 | planner | 20 | -0.078 | +0.044 | [-0.031, +0.131] |
| primary GPT-5.4 mini | droid__gpt-5.4-mini | planner | 20 | +0.060 | +0.018 | [-0.054, +0.105] |
| primary GPT-5.4 mini | droid__gpt-6.1-sol | planner | 20 | +0.069 | +0.062 | [-0.003, +0.131] |
| primary GPT-5.4 mini | droid__gpt-6.1-sol | critic | 20 | +0.020 | +0.013 | [-0.037, +0.065] |
| primary GPT-5.4 mini | droid__kimi-k3 | planner | 20 | -0.035 | +0.010 | [-0.058, +0.084] |
| primary GPT-5.4 mini | droid__kimi-k3 | critic | 19 | -0.102 | -0.069 | [-0.131, -0.012] |
| primary GPT-5.4 mini | droid__qwen3.8-max | planner | 20 | +0.048 | -0.056 | [-0.150, +0.032] |
| primary GPT-5.4 mini | droid__qwen3.8-max | critic | 20 | -0.047 | -0.066 | [-0.151, +0.011] |
| second judge (Kimi K3.1 Pro) | agy__gemini-4-argon-high | planner | 20 | -0.054 | +0.049 | [-0.012, +0.123] |
| second judge (Kimi K3.1 Pro) | agy__gemini-4-argon-high | critic | 20 | -0.156 | -0.034 | [-0.110, +0.040] |
| second judge (Kimi K3.1 Pro) | agy__gemini-4-carbon-high | planner | 20 | -0.077 | -0.076 | [-0.160, -0.008] |
| second judge (Kimi K3.1 Pro) | agy__gemini-4-carbon-high | critic | 20 | -0.177 | -0.059 | [-0.148, +0.021] |
| second judge (Kimi K3.1 Pro) | agy__gemini-4-neon-high | planner | 20 | -0.040 | -0.048 | [-0.121, +0.026] |
| second judge (Kimi K3.1 Pro) | agy__gemini-4-neon-high | critic | 20 | -0.108 | -0.056 | [-0.137, +0.024] |
| second judge (Kimi K3.1 Pro) | claude__claude-haiku-4-5-20251001 | planner | 20 | -0.046 | -0.041 | [-0.107, +0.017] |
| second judge (Kimi K3.1 Pro) | claude__claude-haiku-4-5-20251001 | critic | 20 | -0.051 | -0.018 | [-0.073, +0.036] |
| second judge (Kimi K3.1 Pro) | claude__claude-sonnet-5 | planner | 20 | -0.009 | -0.054 | [-0.186, +0.047] |
| second judge (Kimi K3.1 Pro) | claude__claude-sonnet-5 | critic | 20 | -0.014 | -0.105 | [-0.212, -0.023] |
| second judge (Kimi K3.1 Pro) | codex__gpt-6.1-sol | planner | 20 | -0.005 | +0.066 | [+0.013, +0.121] |
| second judge (Kimi K3.1 Pro) | codex__gpt-6.1-sol | critic | 20 | +0.018 | +0.000 | [-0.037, +0.038] |
| second judge (Kimi K3.1 Pro) | droid__claude-haiku-4-5-20251001 | planner | 20 | -0.059 | +0.044 | [-0.048, +0.153] |
| second judge (Kimi K3.1 Pro) | droid__claude-sonnet-5 | planner | 20 | -0.020 | -0.013 | [-0.068, +0.048] |
| second judge (Kimi K3.1 Pro) | droid__claude-sonnet-5 | critic | 20 | -0.083 | -0.058 | [-0.152, +0.044] |
| second judge (Kimi K3.1 Pro) | droid__deepseek-v4.1-flash | planner | 20 | -0.073 | +0.035 | [-0.038, +0.113] |
| second judge (Kimi K3.1 Pro) | droid__gemini-3.1-pro-preview | planner | 20 | -0.010 | -0.028 | [-0.077, +0.000] |
| second judge (Kimi K3.1 Pro) | droid__gemini-3.1-pro-preview | critic | 17 | -0.157 | -0.049 | [-0.118, +0.000] |
| second judge (Kimi K3.1 Pro) | droid__glm-5.3 | planner | 20 | -0.018 | -0.005 | [-0.071, +0.065] |
| second judge (Kimi K3.1 Pro) | droid__gpt-5.4-mini | planner | 20 | +0.111 | +0.029 | [-0.031, +0.098] |
| second judge (Kimi K3.1 Pro) | droid__gpt-6.1-sol | planner | 20 | +0.035 | -0.021 | [-0.089, +0.046] |
| second judge (Kimi K3.1 Pro) | droid__gpt-6.1-sol | critic | 20 | -0.045 | -0.032 | [-0.098, +0.033] |
| second judge (Kimi K3.1 Pro) | droid__kimi-k3 | planner | 20 | -0.021 | +0.055 | [-0.036, +0.166] |
| second judge (Kimi K3.1 Pro) | droid__kimi-k3 | critic | 19 | -0.068 | -0.043 | [-0.112, +0.013] |
| second judge (Kimi K3.1 Pro) | droid__qwen3.8-max | planner | 20 | +0.006 | +0.030 | [-0.052, +0.112] |
| second judge (Kimi K3.1 Pro) | droid__qwen3.8-max | critic | 20 | -0.058 | +0.007 | [-0.085, +0.115] |

## Within-rule Kendall τ across the nine pilot models (own coverage vs specificity)

| Judge | Rule | τ(own, specificity) | n models |
|---|---|---|---|
| primary GPT-5.4 mini | strict_v2 | 0.39 | 9 |
| primary GPT-5.4 mini | lenient | 0.00 | 9 |
| second judge (Kimi K3.1 Pro) | strict_v2 | 0.56 | 9 |
| second judge (Kimi K3.1 Pro) | lenient | -0.33 | 9 |
