---
title: Codex now reviews its own approvals
date: 2026-12-23
lane: claude-code-agents
dek: Codex 0.180.0 makes automatic approval review the default for eligible workspace-write sessions, and scripts effort from the CLI.
description: What to check in Codex 0.180.0, plus a phone console, a cheap Flash model, and a managed-server release worth watching.
author: Nasif Rahman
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

I checked 7 items today; one is worth trying, untested by me.

**In short**
- Codex 0.180.0 defaults eligible workspace-write sessions to automatic approval review.
- Effort is now a flag in `codex exec` and `codex review`, so scripts can pin it.
- Google put agent approvals on your phone; Moonshot's cheap model has no API yet.

The approval prompt is where autonomous runs go to wait. Codex just moved that wait.

## Check who approves your next Codex run

1. [Codex 0.180.0](https://github.com/openai/codex/releases/tag/rust-v0.180.0) shipped on 23 December, and the change to sit with is a default. Eligible `workspace-write` sessions now default to automatic approval review. Explicit reviewer choices and managed policies still win, so if you set a reviewer yourself, nothing moved. If you never touched it, your next run may stop asking you and start asking the reviewer instead. That is the whole point, and also the risk: fewer interruptions, less of your judgment in the loop. Run one bounded task in a repo you know and read what got approved before you trust it on anything wider.

The rest of the release makes Codex easier to script. `codex exec` and `codex review` take `--effort`, and local runs also take `--verbosity` and `--reasoning-summary`. Local exec can set service tier, approval reviewer, web search, and memory reads directly from the command. For your setup that matters more than it sounds: a review job in CI can now pin its effort level in the command itself, instead of inheriting whatever a config file happened to say that week. Codex can also follow long-running MCP tasks to completion and show live progress in the TUI and exec. Useful, though it is the approval default that changes your day.

**Verdict: try first, Codex 0.180.0 approval default** · Effort: 15 min (estimate) · Evidence: primary docs/changelog

## Three to watch, for three different reasons

2. [Google Antigravity mobile](https://discuss.ai.google.dev/t/google-antigravity-mobile-app-is-now-on-android-and-ios/216846) starts, steers, and approves agents from your phone. A Needs you filter and push-when-blocked keep approvals reachable. Android 14 or iOS 26 or later. Right pattern, wrong price: adopting a second harness to get it.
**Verdict: watch, Antigravity mobile** · Effort: 15 min (estimate) · Evidence: vendor

3. [Kimi K3.2 Flash](https://www.kimi.ai/blog/kimi-k3-2-flash) is a 1M-context Flash model pitched as cheap parallel executors under a stronger orchestrator, planned at $0.30/$1.20 per million tokens in and out. The API and weights are weeks out, and Moonshot warns it can wander outside a task's scope. Promote it when the API opens and you can fence it.
**Verdict: watch, Kimi K3.2 Flash** · Effort: unknown until docs checked · Evidence: vendor

4. [Qwen Code 0.31.0](https://github.com/QwenLM/qwen-code) adds MySQL 8+ storage for its managed server and makes AUTO mode ask before reading outside the workspace. Good guard, team infrastructure you do not run. Release detail here comes from summaries of the official notes, so treat it as provisional.
**Verdict: watch, Qwen Code 0.31.0** · Effort: 1 hour (estimate) · Evidence: aggregator/synthesis

## Approvals are the product now

Look at the shape of the day. Codex automated the approval. Google moved the approval to your phone. Qwen tightened where AUTO mode may read without asking. Three vendors, one argument: the bottleneck is no longer writing code, it is deciding what the agent may do next, and how fast a human or a reviewer can say yes. For your setup the practical move is small. Pin effort in your exec and review commands, watch one automatic approval cycle end to end, and keep the phone console and the cheap Flash fleet on the watch list until they plug into the harness you already run.

## Skipped, and why

- [Claude Code 2.1.355 to 2.1.357](https://github.com/anthropics/claude-code/releases/tag/v2.1.357) (three patch releases; the notes say only bug fixes and reliability improvements)
- [jcode speed claim](https://www.instagram.com/reel/DhRUhZMC7MO/) (social promo, speed claim unverified, no primary checked)
- [MAO orchestration promo](https://www.instagram.com/reel/DhQN6Yjgf_u/) (social promo for another orchestration layer, no primary evidence)

Check your approval setting before your next Codex run. That default is doing more work than any model swap this week.
