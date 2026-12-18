---
title: Stacked reviews land; sandbox retries ask again
date: 2026-12-18
lane: claude-code-agents
dek: "Claude Code reviews a whole branch stack in one run, and Codex now asks before a sandboxed command retries without its restrictions."
description: "Update both CLIs: stacked-branch review and per-parameter MCP rules in Claude Code, sandbox approval fixes in Codex, three watches behind them."
author: Nasif Rahman
slug: stacked-reviews-sandbox-retries-ask-again
tags: [claude-code, codex, coding-agents, orchestration]
scale: normal
window: 2026-12-17/2026-12-18
skill_version: 2.23.0
try: 2
watch: 3
skip: 4
---

Agents, Models & Harnesses · 18 December 2026

# Stacked reviews land; sandbox retries ask again

I checked 9 items from 17-18 December, primary sources first, both tries untested by me.

**In short**
- Claude Code 2.1.352 reviews a branch and everything stacked on it in one `/code-review --stack` run, findings grouped by branch.
- The same release lets a settings rule deny or ask on one MCP tool parameter, so a GitHub tool can be fenced by repository pattern.
- Codex 0.179.0 is the quieter update: a sandboxed command retrying without restrictions now needs its own approval.

## One review run for the whole stack

Update Claude Code and run `/code-review --stack` on your next stacked branch. [Claude Code 2.1.352](https://github.com/anthropics/claude-code/releases/tag/v2.1.352) (17 December) reviews a branch and those it is stacked on in one run, with findings grouped by branch; with `--comment`, each finding goes to its own branch's pull request. Review a stack branch by branch and the same cross-branch finding shows up three times. You end up triaging duplicates instead of bugs.

The permission half matters as much. Settings files now accept deny and ask rules on one parameter of an MCP tool, such as `mcp__github__create_pull_request(repo:acme*)`. Until now the choice was coarse: allow the tool or block it. A parameter rule lets you allow pull requests in your own repositories and ask first everywhere else, which is the shape most real policies have. I would start with one ask rule on the write tool you trust least, not a deny list built from imagination.

Smaller additions in the same release: `/diff` gained tabs for your session's repositories, including one added with `/add-dir`; `sandbox.network.allowLocalPorts` lets sandboxed commands on macOS reach specific localhost ports; workflow agents resume after a usage-limit reset instead of restarting. The countercase is plain: if you never stack branches and run no MCP write tools, this is a routine update, and the review quality of `--stack` on a deep stack is unproven until you run it on yours.

**Verdict: try first, 1. Claude Code 2.1.352** · Effort: 15 min (estimate) · Evidence: primary changelog

## Codex asks before dropping the sandbox

Update Codex for the approval fix, not the TUI polish. [Codex 0.179.0](https://github.com/openai/codex/releases/tag/rust-v0.179.0) (17 December) requires separate approval when a sandboxed command retries without sandbox restrictions, and preserves read-only sandbox restrictions when directories are reached through symlinks. Both fixes close the same hole. A command you approved inside a fence should not quietly run outside it. If you approve retries on autopilot, this release changes what that habit costs.

The visible features are smaller. Ctrl+X then o hides both sidebars without losing your draft, Vim-style motions copy transcript text in select mode, Cloud tasks can be pinned in the agents overview, and files can be opened or revealed from the TUI sidebar on macOS and Linux. Useful, none of it a reason to change how you work. There is no model change in these notes, and 0.180.0 alphas already exist without notes; wait for that stable release before reading anything into them.

**Verdict: try second, 2. Codex 0.179.0** · Effort: 5 min (estimate) · Evidence: primary changelog

## Three watches, each gated on proof

**3. [OpenCode v2.6.3](https://github.com/anomalyco/opencode/releases/tag/v2.6.3)** brings Home back to the Desktop sidebar. It lists every project's sessions by day grouped by server, and re-enables experimental MCP Apps support in Desktop behind the existing flag. Worth it if OpenCode Desktop is already in your rotation; promote it when MCP Apps leave experimental.
**Verdict: watch, 3. OpenCode v2.6.3** · Effort: 15 min (estimate) · Evidence: primary changelog

**4. [clemens33/ae](https://github.com/clemens33/ae)** is a tmux coordination layer: named Claude Code, Codex, OpenCode and other agents message each other, flag when they need you, and resume after a reboot, with quota-aware reseating between profiles. It is also a tiny single-maintainer project installed by curl piped to bash, overlapping fleet tools already on watch here. Promote it when independent daily-use reports or documented permission defaults appear; inspect the installer before any sandbox test.
**Verdict: watch, 4. clemens33/ae** · Effort: 1 hour (estimate) · Evidence: repo

**5. [Claude Conjectures](https://www.anthropic.com/conjectures)** is biology, but the funnel is the transferable part: thousands of agents proposed leads, other agents critiqued, checked novelty against the literature, tried to reproduce the analysis and graded importance, then scientists refined what survived in a monitored forum. Anthropic reports preliminary lab evidence for four of several hundred conjectures, and says some will prove false. Steal the gate order for your own agent fleets; promote the pattern when external labs confirm or refute a meaningful share.
**Verdict: watch, 5. Claude Conjectures funnel** · Effort: 15 min (estimate) · Evidence: vendor

## What these updates cost you

Both tries are updates, so the cost is attention, not money: one stacked review to judge, one approval prompt to stop rubber-stamping. The watches ask for more. A fleet layer owns your sessions and your quota decisions, and neither ae nor the Conjectures funnel comes with repeated-trial reliability numbers you can plan around. That absence is why they stay watches while two changelog fixes lead the day.

## Passed on, each for a stated reason

- [Gemini CLI v0.74.1](https://github.com/google-gemini/gemini-cli/releases/tag/v0.74.1) (single cherry-pick patch; update, nothing to brief)
- [Copilot cloud dotfiles customizations](https://blog.github.com/changelog/2026-12-17-sync-your-copilot-customizations-to-the-cloud-with-dotfiles/) (personal skills and agents syncing to Copilot cloud; covered with the other installable tools)
- [Claude sessions that talk reel, @agentsuniverse.ai](https://www.instagram.com/reel/DhEZWYNxXK0/) (same session-messaging pattern already checked against the docs; no new capability)
- [64 concurrent sub-agents reel](https://www.facebook.com/reel/1215565821142876/) (social claim, unverified; no primary source found)

Do this first: update Claude Code, run `/code-review --stack` on a real stack, and add one ask rule for an MCP write parameter you actually use. I inspected the release notes and tool descriptions only; nothing was installed or run for this brief.
