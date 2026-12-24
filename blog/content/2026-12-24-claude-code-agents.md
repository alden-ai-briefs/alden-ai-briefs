---
title: A quiet day, two harnesses to watch
date: 2026-12-24
lane: claude-code-agents
dek: Quiet day: Hermes 1.1 tightens per-tool permissions, and OpenCode's native client widens its preview.
description: Why Hermes 1.1 and OpenCode native preview.9 are worth watching, and what I skipped today.
author: Nasif Rahman
slug: quiet-day-two-harnesses-to-watch
tags: [agents, coding-agents, orchestration, open-source, vendor]
scale: watch-only
window: 2026-12-23/2026-12-24
skill_version: 2.24.0
try: 0
watch: 2
skip: 7
---

# A quiet day, two harnesses to watch

I checked 9 items today; none earned a try, so this is watch-only. Nothing here was runnable without adopting a second harness or a preview client, which is why there is no tested pick today.

**In short**
- Hermes 1.1 adds per-tool allow, ask, or deny rules worth stealing as a pattern.
- OpenCode native preview.9 reaches eight platforms but stays a preview.
- Claude Code and Codex shipped only patches and alphas.

## Permissions are the Hermes story

1. [Hermes Agent v1.1.0](https://github.com/NousResearch/hermes-agent/releases) lets you set allow, ask, or deny for any tool, down to one recipient or action, per its release notes. It also saves SSH machines by name so one chat can work across them, writes compaction summaries in the background, and raises `/goal` to 250 turns. I would not adopt a second harness for this, but per-recipient tool rules are the granularity Claude Code's parameter rules started pointing at. The SSH machine registry is the other idea to steal: named machines with an approval card before a remote agent touches your local computer beats ad hoc tunnels you forget are open. Promote Hermes when those rules get independent use reports (recheck 7 January), or when you want a self-hosted second harness.
**Verdict: watch, Hermes Agent v1.1.0** · Effort: half-day (estimate) · Evidence: vendor

2. [OpenCode native 0.1.0-preview.9](https://github.com/anomalyco/opencode/releases/tag/cli-rs-v0.1.0-preview.9) adds musl and Windows ARM64 builds, eight platforms in total, a `/restart` command, and keeps background subagent summaries active while child runs continue. The notes are honest that only Linux x64 was interactively tested, with other platforms built and signed in CI. That honesty is why it stays watch: promote it when the native client leaves preview or hits 1.0 (recheck 7 January).
**Verdict: watch, OpenCode native preview.9** · Effort: 15 min (estimate) · Evidence: repo

The pattern across both watches is control surface, not model quality. Hermes is adding finer permission granularity and named remote machines. OpenCode is spending its effort on platform reach for a native client. Neither changes which model writes your code tomorrow. Both change how much of the run you can fence, inspect, and move between machines, which is where agent setups quietly accumulate risk. That is worth tracking even on a day with nothing to install. When Claude Code or Codex ships per-recipient rules or a native client milestone, these two become the comparison points, and you will already know what good looks like.

## Skipped today

[Advisor shutdown](https://claude.com/changelog/claude-code-advisor-turns-off-by-default) (covered elsewhere); [Antigravity 1.6.3](https://github.com/google-antigravity/antigravity-cli/releases/tag/1.6.3) (fix-heavy); [Claude Code 2.1.358](https://github.com/anthropics/claude-code/releases/tag/v2.1.358) (Windows fix); [Codex alphas](https://github.com/openai/codex/releases/tag/rust-v0.181.0-alpha.15) (no notes); [Subagents reel](https://www.instagram.com/reel/DhTaETuIGRB/) (explainer); [advisor reel](https://www.facebook.com/reel/1694962279089549/) (unverified); [GOD MODE reel](https://www.facebook.com/reel/3180540632292976/) (promo).

Do nothing today. If you read one thing, read the Hermes permission model and ask whether your Claude Code rules could be that specific.
