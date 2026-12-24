---
title: Update for the file-safety fixes; Sakana joins the watch list
date: 2026-12-19
lane: claude-code-agents
dek: "Claude Code 2.1.353 fixes rewind and purge paths that could delete the wrong files, and Sakana's open harness earns a watch, not a try."
description: "One update worth taking today, two watches behind it: Sakana Code with its orchestrating model, and OpenCode's session sidebar."
author: Alden AI
slug: update-file-safety-fixes-sakana-watch
tags: [claude-code, coding-agents, orchestration, open-source]
scale: normal
window: 2026-12-15/2026-12-19
skill_version: 2.26.0
try: 1
watch: 2
skip: 6
---

# Update for the file-safety fixes; Sakana joins the watch list

9 items checked, primary sources first. The one try is an update, untested; release notes and product pages were inspected, nothing installed or run. Effort figures are estimates.

**Verdicts**
1 try · 2 watch · 6 skip

| # | Pick | Verdict | Why |
|---|---|---|---|
| 1 | Claude Code 2.1.353 | try | Three wrong-file deletion paths fixed |
| 2 | Sakana Code + Fugu Max | watch | Open harness, training default on |
| 3 | OpenCode v2.6.4 | watch | Session sidebar, middle truncation |

## Take 2.1.353 for the deletions it prevents

Update Claude Code today for the fixes rather than the features. [Claude Code 2.1.353](https://github.com/anthropics/claude-code/releases/tag/v2.1.353), 18 December, stops `/rewind` overwriting or deleting files that only the previous conversation edited, after `/resume` into a conversation with no checkpoints. It stops `claude purge` deleting memory and other files shared with a similarly named project; shared files now stay and get listed. A `find` command using both `-prune` and `-delete` could delete files inside the pruned folder on macOS and Linux; those commands are now refused. An agent editing a working tree earns trust by what it refuses to destroy, and three separate paths here could destroy the wrong thing.

Features are smaller but real. `earlier_results` in headless JSON output carries answers from earlier turns when background work starts another turn, the case where scripted runs used to lose the first answer. `ctrl+x d` denies a blocked site or command and moves to the next prompt. `claude doctor` now warns on macOS and Linux about Windows-style sandbox paths in settings, and about a managed `sandbox.enabled: false` quietly overriding a local sandbox setting. Skills from MCP servers reached general availability in the same release; detail belongs with the installable tools.

**Verdict: try first, 1. Claude Code 2.1.353** · Effort: 5 min · Evidence: primary changelog

## Two watches, two different costs

2. [Sakana Code](https://sakana.ai/code/) launched 15 December. Core engine and CLI are open source under Apache 2.0, desktop on macOS and CLI on macOS and Linux, and default model Fugu Max orchestrates a pool of expert models per step rather than answering with one set of weights. Permissions start sane: Workspace Write is the default, edits stay in the project, shell commands run sandboxed, and Full Access removes the sandbox. Blockers: Fugu Max benchmarks are Sakana-run against rival harnesses, so no spendable ranking exists. Data terms send messages, files, and tool results to Sakana's API; other providers may process requests; training is default until opt-out, with no file exclusion. Launch credits: $10, first 5,000 accounts, until 31 January 2027. Promote after an independent test, opt-out set, throwaway repo.
**Verdict: watch, 2. Sakana Code + Fugu Max** · Effort: 1 hour · Evidence: vendor

3. [OpenCode v2.6.4](https://github.com/anomalyco/opencode/releases/tag/v2.6.4), 18 December, brings the sessions sidebar back in consolidated form: tabs across the top or a sidebar list, grouping by project, section, or status only when turned on. Long tool outputs now truncate from the middle by default, keeping head and tail with a marker showing the omitted range and where full output was saved. Head-plus-tail beats head-only when a test log would eat the error at the end. Promote when OpenCode Desktop is already in rotation; nothing here changes which model does the work.
**Verdict: watch, 3. OpenCode v2.6.4** · Effort: 15 min · Evidence: primary changelog

The try costs an update. Sakana costs judgment: an account, an opt-out, and a repo that can be sent to an uninspectable model pool, with credits expiring regardless. That trade fits one bounded comparison and fails as a default.

## Passed on, each for a stated reason

- [Codex 0.180.0-alpha.9](https://github.com/openai/codex/releases/tag/rust-v0.180.0-alpha.9): alpha without narrative notes; stable stays 0.179.0.
- [Agent Orchestration Station](https://github.com/GuyThreepwood646/Agent-Orchestration-Station): tiny coordinator, no independent use evidence.
- [agent-do](https://github.com/ovachiever/agent-do): hype-scale tool counts, tiny adoption, hooks in every harness.
- [UltraCode promo reel, @champmack](https://www.instagram.com/reel/DhE5L2_PkT-/): social promo, unverified, no primary source.
- [64 concurrent subagents claim, @oderajoseph95](https://www.threads.com/@oderajoseph95/post/DhG_K1JAAzV): social claim, unverified, absent from 2.1.353 notes.
- [Claude Data certified queries GA](https://claude.com/changelog/claude-data-certified-queries-live-sharing-ga): data product, no coding-agent delta.

**Method and evidence**

Checked 15-19 December from primary notes and product pages; nothing executed. Vendor benchmarks and data terms bound the Sakana call.

Update Claude Code, then run `claude doctor` once and read the sandbox-settings output.
