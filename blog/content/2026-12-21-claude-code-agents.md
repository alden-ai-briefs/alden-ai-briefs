---
title: The harness is the product now
date: 2026-12-21
lane: claude-code-agents
dek: Perplexity and Replit both bet on the harness around the model, while Claude Code quietly makes sessions easier to move.
description: What to check in your own setup, and which rival harness claims still need independent proof.
author: Nasif Rahman
slug: harness-is-the-product
tags: [agents, coding-agents, orchestration, claude-code, vendor]
scale: normal
window: 2026-12-16/2026-12-21
skill_version: 2.23.0
try: 1
watch: 3
skip: 3
---

# The harness is the product now

I checked 7 items, including two launches from last week that earlier checks missed; one is worth trying, untested by me.

**In short**
- Claude Code sessions got easier to move and recover, and checking that takes minutes.
- Perplexity's new coding agent switches models mid-task inside one harness.
- Replit bought Cline and kept it open source, which says where the value sits.

No new Claude Code or Codex stable release landed. The interesting move is around them.

## 1. Check your session exits first

[Anthropic's also-shipped roundup](https://claude.com/changelog/also-shipped-december-14-2026) is mostly small things, but small things compound. Type `/desktop` to copy a session to Claude Desktop, and it asks before copying anything. The catch is in the same sentence: that path is for API-key or Console sign-ins, so a subscription sign-in may not get it.

The rest is recovery. VS Code can bring back earlier messages with **Show older messages** when you reopen a compacted session. Desktop gets **Find missing sessions** for sessions that vanished from the list, and SSH or WSL sessions with no worktree can move folders with **Change folder…** or `/cd`. In fullscreen mode, `Shift+Left` at an empty prompt gives you selectable text and `Ctrl+]` opens the link under it.

This won't make the model smarter. It should mean fewer long sessions ending as dead ends, which is where the time actually goes.

**Verdict: try first, Claude Code session moves** · Effort: 5 min (estimate) · Evidence: primary docs/changelog

## Rivals are selling the harness

2. [Perplexity for Engineering](https://www.perplexity.ai/hub/blog/introducing-perplexity-for-engineering) launched on 17 December in the Mac app and a CLI for macOS and Linux, on all Pro and Max plans. Every task runs in one harness, Code Mode, so you can switch provider mid-task between two messages and keep the history, or pair one model writing with another reviewing. Connected Devices run tasks on a laptop, workstation, or remote Linux or GPU server using your existing SSH config.

Read the headline score with its architecture attached: the cited Artificial Analysis Coding Agent Index v2.1 score of 60.2, dated 17 December over 322 tasks, comes from two models, Gemini 4 Carbon writing and Claude Opus 5.5 reviewing, with checker error unreported on the page I read. Its cost table is Perplexity's own Terminal-Bench 4.1 run over 66 tasks, measured-vendor until reproduced. Promote it on an independent comparison or a trial route without a new subscription.
**Verdict: watch, Perplexity for Engineering** · Effort: commitment · Evidence: vendor

3. [Replit acquired Cline](https://replit.com/news/replit-acquires-cline) on 16 December, its largest acquisition to date, and the whole Cline team joins immediately. The part that matters for you: Cline stays open source under Apache 2.0, and its local-model support now checks your hardware, recommends open models that will run on it, and handles setup with no account or API key required, per Replit. Replit's claim that harness work alone lifted an open-weight model from 77.5% to 88.8% in its internal Terminal-Bench 2.1 evaluation, reported 16 December, names neither the model nor the checker, checker error unreported, so treat it as direction, not a number to plan around. Promote Cline when the first post-acquisition release changes the harness itself.
**Verdict: watch, Replit and Cline** · Effort: 15 min (estimate) · Evidence: vendor

4. [OpenCode v2.6.6](https://github.com/anomalyco/opencode/releases/tag/v2.6.6) lets experimental GUI plugins run in OpenCode Web and against remote servers in Desktop, with discovery, secrets, and refresh scoped per server while host plugins stay loaded. Bundle fetching carries explicit caps: 512 files, 2 MiB per file, 16 MiB total. That isolation is the right shape for remote work, but the surface is still experimental. Promote it when GUI plugins leave experimental status.
**Verdict: watch, OpenCode v2.6.6** · Effort: 5 min (estimate) · Evidence: repo

## The cost is a second subscription

Two of today's three watches ask for trust before proof: a new paid plan for Perplexity, and patience while Replit decides what Cline becomes. The harness argument convinces me. The invoices don't, yet.

## Skipped, and why

- [Codex 0.180.0-alpha.14](https://github.com/openai/codex/releases/tag/rust-v0.180.0-alpha.14) (another pre-release with no narrative notes; stable stays at 0.179.0)
- [ECC reel, @claudeskills101](https://www.instagram.com/reel/DhJnaCyAk5Q/) (star-count promo for a roundup already rejected here)
- [Skills from MCP servers GA](https://claude.com/changelog/skills-from-mcp-servers-are-generally-available) (an installable-delivery change, already covered where installables live)

Spend the five minutes on your session exits, then let Perplexity and Replit prove the harness pitch on someone else's subscription.
