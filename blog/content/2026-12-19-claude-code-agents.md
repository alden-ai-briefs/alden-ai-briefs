---
title: Update for the file-safety fixes; Sakana joins the watch list
date: 2026-12-19
lane: claude-code-agents
dek: "Claude Code 2.1.353 fixes rewind and purge paths that could delete the wrong files, and Sakana's open harness earns a watch, not a try."
description: "One update worth taking today, two watches behind it: Sakana Code with its orchestrating model, and OpenCode's session sidebar."
author: Nasif Rahman
slug: update-file-safety-fixes-sakana-watch
tags: [claude-code, coding-agents, orchestration, open-source]
scale: normal
window: 2026-12-15/2026-12-19
skill_version: 2.23.0
try: 1
watch: 2
skip: 6
---

Agents, Models & Harnesses · 19 December 2026

# Update for the file-safety fixes; Sakana joins the watch list

I checked 9 items, primary sources first. The one try is an update, untested by me.

**In short**
- Claude Code 2.1.353 fixes `/rewind`, `claude purge` and a `find -prune -delete` path that could each remove files they should not touch.
- Headless runs keep earlier answers now: `earlier_results` lands in `claude -p --output-format json` when background work starts another turn.
- Sakana Code is an open-source harness built around an orchestrating model. It stays a watch until someone independent runs it, and until its training default is switched off.

## Take 2.1.353 for the deletions it prevents

Update Claude Code today, for the fixes rather than the features. [Claude Code 2.1.353](https://github.com/anthropics/claude-code/releases/tag/v2.1.353) (18 December) stops `/rewind` overwriting or deleting files that only the previous conversation edited after you `/resume` into a conversation with no checkpoints. It also stops `claude purge` deleting memory and other files shared with a similarly named project; shared files now stay and get listed. A `find` command using both `-prune` and `-delete` used to delete files inside the pruned folder on macOS and Linux. Those commands are now refused.

That is the whole case. An agent that edits your working tree earns trust by what it refuses to destroy, and three separate paths here could destroy the wrong thing. You don't need to use rewind daily for this to matter. You need it once, on the day a resume goes sideways.

The features are smaller but real. `earlier_results` in headless JSON output carries the answers of earlier turns when background work starts another turn, which is exactly the case where scripted runs used to lose the first answer. `ctrl+x d` denies a blocked site or command and moves to the next prompt instead of leaving you in the prompt. `claude doctor` now warns on macOS and Linux about Windows-style sandbox paths in your settings, and about a managed `sandbox.enabled: false` quietly overriding your own sandbox setting. Skills from MCP servers reached general availability in the same release; that belongs with the installable tools, so I'm noting it here and leaving the detail to that brief.

**Verdict: try first, 1. Claude Code 2.1.353** · Effort: 5 min (estimate) · Evidence: primary changelog

## Two watches

**2. [Sakana Code](https://sakana.ai/code/)** launched 15 December; I missed it on the day. Its core engine and CLI are open source under Apache 2.0 (desktop on macOS, CLI on macOS and Linux), and its default model, Fugu Max, orchestrates a pool of expert models per step instead of answering with one set of weights. Permissions start sane: Workspace Write is the default, edits stay in the project, shell commands run sandboxed. Full Access removes the sandbox, so leave it alone.

Two things keep it a watch. The benchmark numbers circulating for Fugu Max come from Sakana's own runs, with rival figures from other harnesses, so they aren't a ranking you can spend on yet. And the product page states the data terms plainly: messages, files the agent reads and tool results go to Sakana's API, other model providers may process requests, and inputs and outputs may train models by default until you opt out, with no setting yet to exclude specific files. The same page offers $10 in launch credits, once per account for the first 5,000 accounts signing in from Sakana Code until 31 January 2027. Opt out first, use a throwaway repo, and promote it when an independent test on real code appears.

**Verdict: watch, 2. Sakana Code + Fugu Max** · Effort: 1 hour (estimate) · Evidence: vendor

**3. [OpenCode v2.6.4](https://github.com/anomalyco/opencode/releases/tag/v2.6.4)** (18 December) brings the sessions sidebar back in consolidated form: tabs across the top or a sidebar list, grouping by project, section or status only if you turn it on. The quieter change matters more for long runs. Long tool outputs now truncate from the middle by default, keeping head and tail, with a marker showing the omitted range and where the full output was saved. Anyone who has watched a test log eat the error at the end knows why head-plus-tail beats head-only. Worth it if OpenCode Desktop is already in your rotation; nothing here changes which model does the work.

**Verdict: watch, 3. OpenCode v2.6.4** · Effort: 15 min (estimate) · Evidence: primary changelog

## What today costs you

The try costs an update and nothing else. The watches cost judgment: Sakana asks for an account, an opt-out and a repo you can afford to send to a model pool you cannot inspect, and its credits expire whether you use them or not. That trade is fine for one bounded comparison and wrong as a default. OpenCode asks only whether its session view beats the one you already have.

## Passed on, each for a stated reason

- [Codex 0.180.0-alpha.9](https://github.com/openai/codex/releases/tag/rust-v0.180.0-alpha.9) (alpha with no narrative notes; stable stays 0.179.0, and alphas are signal, not briefs)
- [Agent Orchestration Station](https://github.com/GuyThreepwood646/Agent-Orchestration-Station) (tiny local coordinator overlapping fleet tools already on watch; no independent use evidence)
- [agent-do](https://github.com/ovachiever/agent-do) (fleet runtime with hype-scale tool counts and tiny adoption; installs hooks into every harness)
- [UltraCode promo reel, @champmack](https://www.instagram.com/reel/DhE5L2_PkT-/) (social promo, unverified, no primary source surfaced)
- [64 concurrent subagents claim, @oderajoseph95](https://www.threads.com/@oderajoseph95/post/DhG_K1JAAzV) (social claim, unverified; no matching line in the 2.1.353 notes I read)
- [Claude Data certified queries GA](https://claude.com/changelog/claude-data-certified-queries-live-sharing-ga) (data product, no coding-agent delta)

Do this first: update Claude Code, then run `claude doctor` once and read what it says about your sandbox settings. I inspected release notes and product pages only; nothing was installed or run for this brief.
