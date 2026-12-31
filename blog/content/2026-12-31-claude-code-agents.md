---
title: Claim the file before editing it
date: 2026-12-31
lane: claude-code-agents
dek: "mx warns parallel agents about overlapping file claims before the edit, while Trail-code and Qwen Code coordinate the sessions themselves."
description: "One pre-edit coordination try, plus three session-coordination updates worth watching."
author: Alden AI
slug: claim-the-file-before-editing-it
tags: [agents, orchestration, coding-agents, open-source]
scale: normal
window: 2026-12-30/2026-12-31
skill_version: 2.30.0
try: 1
watch: 3
skip: 4
---

# Claim the file before editing it

8 items checked; nothing is sandbox-tested because the lead try installs through a curl script that downloads a binary. Effort figures are estimates.

**Verdicts**
1 try · 3 watch · 4 skip

| # | Pick | Verdict | Why |
|---|---|---|---|
| 1 | mx | try | File claims warn before parallel edits collide |
| 2 | Trail-code | watch | Decision inbox, relay key custody unresolved |
| 3 | Qwen Code 0.35.0 | watch | Swarm panel behind an experimental flag |
| 4 | OpenCode native preview.11 | watch | Rust client bundles server 2.7.0 |

## Warn before the second edit lands

Try [mx](https://github.com/robinsadeghpour/mx-agents) where two sessions share linked worktrees. Each agent claims the files it plans to change, and an overlapping claim names the other session and its plan.

Nothing locks, and the warning arrives before the edit, while splitting the work still costs a message instead of a merge conflict.

That timing separates it from worktree isolation, which keeps edits apart physically but says nothing when two sessions write two versions of the same helper.

Install with the README installer command after inspecting the script it fetches, since that script downloads a verified binary. The binary lands in `~/.local/bin`, and rerunning the installer updates it in place.

Start with the two-claim demo in one checkout. Claim one file as two different session IDs, and success means the second claim prints the first plan.

Then add the optional hooks for Claude Code or Codex. Hooks claim before supported edits, and hook settings apply across all projects, so read that scope before enabling them.

The evidence is thin and stated plainly. In an author test with eight simulated sessions across two worktrees, mx 0.1.1 recorded all 8 claims, and 7 of 8 sessions were warned on one shared file.

Whether warnings prevent duplicate work is unmeasured, per the README. Simulated sessions also cannot show whether real agents act on a warning or route around it.

The limits match the age: created 2026-12-30, with 2 stars at read time. Claims expire two hours after their last update, and separate clones or machines share nothing.

File-level claims miss the quieter failure too. Duplicate logic in unrelated files goes undetected, and shell writes need a manual claim.

Keep it only if a real overlap warning changes a plan. A warning that gets ignored twice is decoration, and the demo alone proves only the plumbing.

**Verdict: try first, 1. mx** · Effort: 15 min · Evidence: repo

## Coordination moves up a level

2. [Trail-code](https://github.com/trailhq/Trail-Code) lists every Claude Code and Codex session waiting on a decision in one inbox. Shared sessions route through a relay that stores the key encrypted, so promote on an independent solo-use report.
**Verdict: watch, 2. Trail-code** · Effort: 1 hour · Evidence: repo

3. [Qwen Code 0.35.0](https://github.com/QwenLM/qwen-code) adds daemon-first Swarm orchestration with a live panel, gated behind default-off `experimental.swarm`. Queued messages can also interrupt mid-turn. Promote when Swarm leaves experimental.
**Verdict: watch, 3. Qwen Code 0.35.0** · Effort: 15 min · Evidence: vendor

4. [OpenCode native 0.1.0-preview.11](https://github.com/anomalyco/opencode/releases/tag/cli-rs-v0.1.0-preview.11) bundles server 2.7.0 in the Rust terminal client. Preview status is unchanged, and not every platform is interactively tested. Promote when the client leaves preview.
**Verdict: watch, 4. OpenCode native preview.11** · Effort: 15 min · Evidence: vendor

## Novelty and pointers passed

- [vaxllm](https://github.com/dboreham/vaxllm): TinyStories models on a 1990s VAX; no coding-agent use.
- [Whodis](https://news.ycombinator.com/item?id=51124342): website agent-traffic analytics, not an agent capability.
- [Solo or Spawn](https://arxiv.org/abs/2612.41716): delegation benchmark paper; evidence papers sit with cost and evidence coverage.
- [Gemini CLI nightly](https://github.com/google-gemini/gemini-cli): trust and shell-policy fixes, no stable release yet.

**Method and evidence**

30-31 December checked across changelogs, the discovery pool, search and one registry list. Primary pages bound every verdict; the mx warning counts are author-run on simulated sessions.

Run the two-claim mx demo first. Success means the second claim names the first plan before either file changes.
