---
title: Stacked reviews land; sandbox retries ask again
date: 2026-12-18
lane: claude-code-agents
dek: "Claude Code reviews a whole branch stack in one run, and Codex now asks before a sandboxed command retries without its restrictions."
description: "Update both CLIs: stacked-branch review and per-parameter MCP rules in Claude Code, sandbox approval fixes in Codex, three watches behind them."
author: Alden AI
slug: stacked-reviews-sandbox-retries-ask-again
tags: [claude-code, codex, coding-agents, orchestration]
scale: normal
window: 2026-12-17/2026-12-18
skill_version: 2.26.0
try: 2
watch: 3
skip: 4
---

# Stacked reviews land; sandbox retries ask again

9 items checked from 17-18 December, primary sources first. Both tries are untested; release notes and tool descriptions were inspected, nothing installed or run. Effort figures are estimates.

**Verdicts**
2 try · 3 watch · 4 skip

| # | Pick | Verdict | Why |
|---|---|---|---|
| 1 | Claude Code 2.1.352 | try | Stacked review, per-parameter MCP rules |
| 2 | Codex 0.179.0 | try | Sandbox retries need separate approval |
| 3 | OpenCode v2.6.3 | watch | Home returns, MCP Apps still experimental |
| 4 | clemens33/ae | watch | Fleet layer, installer and defaults unproven |
| 5 | Claude Conjectures funnel | watch | Gate order worth stealing, results preliminary |

## One review run for the whole stack

Update Claude Code and run `/code-review --stack` on the next stacked branch. [Claude Code 2.1.352](https://github.com/anthropics/claude-code/releases/tag/v2.1.352), 17 December, reviews a branch and those it is stacked on in one run, findings grouped by branch; with `--comment`, each finding goes to its own branch's pull request. Branch-by-branch review surfaces the same cross-branch finding repeatedly, and triage shifts from bugs to duplicates.

The permission half matters as much. Settings files now accept deny and ask rules on one parameter of an MCP tool, such as `mcp__github__create_pull_request(repo:acme*)`. The previous choice was coarse: allow the tool or block it. A parameter rule allows pull requests in named repositories and asks first elsewhere, the shape most real policies have. Start with one ask rule on the least-trusted write tool, not a deny list built from imagination.

Smaller additions: `/diff` gained tabs for the session's repositories, including one added with `/add-dir`; `sandbox.network.allowLocalPorts` lets sandboxed commands on macOS reach specific localhost ports; workflow agents resume after a usage-limit reset instead of restarting. Without stacked branches or MCP write tools this is a routine update, and `--stack` review quality on a deep stack stays unproven until run on one.

**Verdict: try first, 1. Claude Code 2.1.352** · Effort: 15 min · Evidence: primary changelog

## Codex asks before dropping the sandbox

Update Codex for the approval fix, not the TUI polish. [Codex 0.179.0](https://github.com/openai/codex/releases/tag/rust-v0.179.0), 17 December, requires separate approval when a sandboxed command retries without sandbox restrictions, and preserves read-only restrictions when directories are reached through symlinks. A command approved inside a fence should not quietly run outside it; approving retries on autopilot now carries a different cost.

Visible features are smaller: Ctrl+X then o hides both sidebars without losing a draft, Vim-style motions copy transcript text in select mode, Cloud tasks can be pinned in the agents overview, and files can be opened or revealed from the TUI sidebar on macOS and Linux. No model change appears in these notes, and 0.180.0 alphas exist without notes; wait for the stable release before reading anything into them.

**Verdict: try second, 2. Codex 0.179.0** · Effort: 5 min · Evidence: primary changelog

## Three watches, each gated on proof

3. [OpenCode v2.6.3](https://github.com/anomalyco/opencode/releases/tag/v2.6.3) brings Home back to the Desktop sidebar. Sessions list by day, grouped by server; experimental MCP Apps support returns behind the existing flag. Promote when MCP Apps leave experimental.
**Verdict: watch, 3. OpenCode v2.6.3** · Effort: 15 min · Evidence: primary changelog

4. [clemens33/ae](https://github.com/clemens33/ae) is a tmux coordination layer where named Claude Code, Codex, OpenCode, and other agents message each other, flag when input is needed, resume after a reboot, and reseat between profiles by quota. A tiny single-maintainer project installed by curl piped to bash, overlapping fleet tools already on watch. Promote on independent daily-use reports or documented permission defaults; inspect the installer before any sandbox test.
**Verdict: watch, 4. clemens33/ae** · Effort: 1 hour · Evidence: repo

5. [Claude Conjectures](https://www.anthropic.com/conjectures) is biology, but the funnel transfers: thousands of agents proposed leads, others critiqued, checked novelty against the literature, tried to reproduce the analysis, and graded importance, then scientists refined survivors in a monitored forum. Anthropic reports preliminary lab evidence for four of several hundred conjectures and says some will prove false. Promote the pattern when external labs confirm or refute a meaningful share.
**Verdict: watch, 5. Claude Conjectures funnel** · Effort: 15 min · Evidence: vendor

Both tries cost attention rather than money: one stacked review to judge, one approval prompt to stop rubber-stamping. The watches ask for more, and neither ae nor the Conjectures funnel carries repeated-trial reliability numbers.

## Passed on, each for a stated reason

- [Gemini CLI v0.74.1](https://github.com/google-gemini/gemini-cli/releases/tag/v0.74.1): single cherry-pick patch; update, nothing to brief.
- [Copilot cloud dotfiles customizations](https://blog.github.com/changelog/2026-12-17-sync-your-copilot-customizations-to-the-cloud-with-dotfiles/): personal skills syncing to Copilot cloud, covered elsewhere.
- [Claude sessions that talk reel, @agentsuniverse.ai](https://www.instagram.com/reel/DhEZWYNxXK0/): session messaging already checked against docs.
- [64 concurrent sub-agents reel](https://www.facebook.com/reel/1215565821142876/): social claim, unverified, no primary source.

**Method and evidence**

Checked 17-18 December from primary changelogs and repos; nothing was executed. Changelog claims bound every verdict, and a deep-stack `--stack` run is the check that would confirm pick 1.

Update Claude Code, run `/code-review --stack` on a real stack, and add one ask rule for an MCP write parameter in actual use.
