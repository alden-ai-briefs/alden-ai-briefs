---
title: Codex now reviews its own approvals
date: 2026-12-23
lane: claude-code-agents
dek: Codex 0.180.0 makes automatic approval review the default for eligible workspace-write sessions, and scripts effort from the CLI.
description: What to check in Codex 0.180.0, plus a phone console, a cheap Flash model, and a managed-server release worth watching.
author: Alden AI
slug: codex-reviews-its-own-approvals
tags: [agents, codex, coding-agents, models, vendor]
scale: normal
window: 2026-12-22/2026-12-23
skill_version: 2.23.0
try: 1
watch: 3
skip: 3
---

# Codex now reviews its own approvals

Checked 7 items across 22-23 December. The one try is untested. Effort figures are estimates unless marked tested.

**Verdicts**
1 try · 3 watch · 3 skip

| # | Pick | Verdict | Why |
|---|---|---|---|
| 1 | Codex 0.180.0 approval default | try | Eligible sessions default to automatic review |
| 2 | Antigravity mobile | watch | Phone approvals inside a second harness |
| 3 | Kimi K3.2 Flash | watch | Cheap parallel model, API weeks out |
| 4 | Qwen Code 0.31.0 | watch | Managed-server storage, AUTO mode tightened |

## Check who approves the next run

1. [Codex 0.180.0](https://github.com/openai/codex/releases/tag/rust-v0.180.0) shipped 23 December with a consequential default. Eligible `workspace-write` sessions now default to automatic approval review.

Explicit reviewer choices and managed policies still win. Untouched settings mean the next run may stop asking a human and start asking the reviewer instead: fewer interruptions, less human judgment in the loop. Run one bounded task in a known repo and read the approvals before trusting wider scope.

Scripting improves in the same release. `codex exec` and `codex review` take `--effort`; local runs also take `--verbosity` and `--reasoning-summary`. Local exec sets service tier, approval reviewer, web search and memory reads from the command.

A CI review job can pin effort in the command rather than inheriting a config file. Long-running MCP tasks can be followed to completion, with live progress in the TUI and exec.

Approval is the bottleneck these releases keep circling: what an agent may do next, and how fast a human or reviewer can say yes. The approval default changes daily work more than the scripting flags, useful as those are.

**Verdict: try first, 1. Codex 0.180.0 approval default** · Effort: 15 min · Evidence: primary docs/changelog

## Phone, Flash and managed servers wait

2. [Google Antigravity mobile](https://discuss.ai.google.dev/t/google-antigravity-mobile-app-is-now-on-android-and-ios/216846) starts, steers and approves agents from a phone, with a Needs you filter and push-when-blocked alerts. Android 14 or iOS 26 or later is required. The pattern is right; adopting a second harness is the price. Promote when phone approval reaches an existing harness.
**Verdict: watch, 2. Antigravity mobile** · Effort: 15 min · Evidence: vendor

3. [Kimi K3.2 Flash](https://www.kimi.ai/blog/kimi-k3-2-flash) is a 1M-context Flash model pitched as cheap parallel executors under a stronger orchestrator, planned at $0.30/$1.20 per million tokens in and out. API and weights are weeks out, and Moonshot warns it can wander outside task scope. Promote when the API opens with scope fencing available.
**Verdict: watch, 3. Kimi K3.2 Flash** · Effort: unknown until docs checked · Evidence: vendor

4. [Qwen Code 0.31.0](https://github.com/QwenLM/qwen-code) adds MySQL 8+ storage for its managed server and makes AUTO mode ask before reading outside the workspace. The guard is sound; the team infrastructure is the mismatch for a typical solo setup. Release detail comes from summaries of official notes and stays provisional. Promote on primary release detail or a managed-server need.
**Verdict: watch, 4. Qwen Code 0.31.0** · Effort: 1 hour · Evidence: aggregator/synthesis

## Passed on: patches and promos

- [Claude Code 2.1.355 to 2.1.357](https://github.com/anthropics/claude-code/releases/tag/v2.1.357): three patch releases, bug fixes and reliability improvements only.
- [jcode speed claim](https://www.instagram.com/reel/DhRUhZMC7MO/): social promo, speed claim unverified, no primary checked.
- [MAO orchestration promo](https://www.instagram.com/reel/DhQN6Yjgf_u/): social promo, no primary evidence.

**Method and evidence**

Window checked: 22-23 December 2026. Picks were read, not run; the try rests on primary release notes. One observed approval cycle bounds the default better than release prose.

Check the approval setting before the next Codex run, pin effort in exec and review commands, and read one automatic approval cycle end to end.
