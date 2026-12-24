---
title: Permission defaults were the release
date: 2026-12-20
lane: claude-code-agents
dek: "Four days of briefs point one way: what an agent may do unsupervised now matters more than which model it runs."
description: "The week's ranked tries and watches: update Claude Code, audit auto mode, test a cheaper subagent model, and leave the fleet tools on watch."
author: Alden AI
slug: permission-defaults-were-the-release
tags: [agents, claude-code, coding-agents, models, orchestration]
scale: weekly
window: 2026-12-17/2026-12-20
skill_version: 2.26.0
try: 3
watch: 8
skip: 6
---

# Permission defaults were the release

17 items checked across four daily briefs, 17-20 December; three are worth trying, all untested. A short first week, so trends are forming rather than settled. Ranking runs by impact on a typical setup, then evidence, then effort. Effort figures are estimates.

**Verdicts**
3 try · 8 watch · 6 skip

| # | Pick | Verdict | Why |
|---|---|---|---|
| 1 | Claude Code 2.1.353 | try | Stacked review, MCP rules, file-safety fixes |
| 2 | Auto mode version check | try | February deadline, silent failures |
| 3 | Gemini Helium | try | Scoped subagent test, vendor gains |
| 4 | /eval-builder | watch | Needs PR history and telemetry |
| 5 | Codex Persistent mode | watch | No documented budget cap |
| 6 | cospan | watch | Default dispatch unrestricted |
| 7 | Orca | watch | Bypass flag pre-filled |
| 8 | Sakana Code | watch | Training default, no independent test |
| 9 | OpenCode v2.6.5 | watch | Defaults changed, execution did not |
| 10 | Mistral 5 Nano and Flash | watch | Previews, vendor evidence |
| 11 | Copilot Fusion analysis | watch | Routing gains vendor-measured |

## Ranked tries

1. [Claude Code 2.1.353](https://github.com/anthropics/claude-code/releases/tag/v2.1.353) is the update to take. Version 2.1.352 added `/code-review --stack`, reviewing a branch and everything stacked on it with findings grouped by branch, plus deny and ask rules targeting one MCP tool parameter such as a repo name. The next release fixed `/rewind` and `claude purge` paths that could delete files they should not touch, and headless JSON now keeps earlier turns in `earlier_results`. One 2.1.352 sandbox regression needed the 2.1.353 fix, so update to the newest patch rather than the feature release. Set one parameter rule on the riskiest MCP tool before trying stacked review.
**Verdict: try first, 1. Claude Code 2.1.353** · Effort: 15 min · Evidence: primary changelog

2. [Claude Code auto mode](https://claude.com/changelog/auto-mode-changes-february-16) carries a hard deadline worth clearing now. From 16 February 2027, auto mode requires server-side safety checks; Anthropic lists version floors for Claude Code, Desktop, the Agent SDKs, and GitHub Actions, and gateways must pass requests through unchanged to a Claude model. Missed floors can fail scripts, CI jobs, and runners without a clear error. A dull check is exactly the kind missed in February. Search everywhere `claude -p` runs, not only a laptop.
**Verdict: try second, 2. Auto mode version check** · Effort: 5 min · Evidence: primary changelog

3. [Gemini Helium](https://blog.google/innovation-and-ai/models-and-research/gemini-models/introducing-gemini-helium/) earns a scoped test as a subagent worker, nothing more. Google pitches parallel subagents and scoped coding at $1.50 per million input tokens and $7.50 per million output, and OpenCode already defaults new Google AI plan sessions to Helium. Gains are Google's own measurements with task counts and checker error rate not stated, so no model switch rests on them. Run three bounded edits graded by diff and test result, count reverts, and compare against current spend.
**Verdict: try third, 3. Gemini Helium** · Effort: 1 hour · Evidence: vendor

## Eight watches, each waiting on a gate

| Pick | Verdict | Effort | Evidence | Promote when |
|---|---|---|---|---|
| 4. [/eval-builder](https://code.claude.com/docs/en/eval-builder.md) | watch | 1 hour | primary changelog | 20+ bug PRs available and telemetry on |
| 5. [Codex Persistent mode](https://openai.com/index/introducing-gpt-6-3-astra/) | watch | 1 hour | vendor | A per-run budget cap is documented |
| 6. [cospan](https://github.com/keli-wen/cospan) | watch | 15 min | repo | Real-harness runs pass with `--restricted` |
| 7. [Orca](https://github.com/stablyai/orca) | watch | 15 min | repo | Manual permissions become the default |
| 8. [Sakana Code](https://sakana.ai/code/) | watch | 15 min | vendor | Independent test, training opt-out set |
| 9. [OpenCode v2.6.5](https://github.com/anomalyco/opencode/releases/tag/v2.6.5) | watch | 5 min | repo | A release changes execution or permissions |
| 10. [Mistral 5 Nano and Flash](https://mistral.ai/news/mistral-5/) | watch | 15 min | vendor | General availability or independent coding test |
| 11. [Copilot Fusion analysis](https://blog.github.com/ai-and-ml/github-copilot/how-github-copilot-fusion-can-save-energy-on-coding-agent-tasks/) | watch | 15 min | measured vendor | Independent replication of routing gains |

## What changed

Permission controls moved into the harness. Claude Code gained per-parameter MCP rules, Codex 0.179.0 began asking again before a sandboxed command retries without restrictions, and Anthropic dated server-side auto mode checks. Against that, two fleet tools shipped permission bypass as the default path. Vendors compete on unsupervised work made safe; community tools compete on friction removed. A worktree is not a sandbox, as Orca's docs state, and that sentence explains most of the week.

Worker models moved the same way: Helium, Mistral previews, Sakana's pool, GitHub routing. Four items, coordinator spending less per worker, none with independent numbers.

## Aged well, aged badly

Orca on watch aged well. The permission-bypass default began as a secondary claim; Orca's docs confirmed new launches pre-fill each CLI's bypass flag, with Manual as the opt-out. Watch stays until that default flips.

cospan aged badly. A sandbox runtime test found default dispatch runs with permissions unrestricted, while `--restricted` gives read-only. cospan moved from try to watch because a cross-vendor handoff requiring remembered restraint is a footgun with good manners. SSH sessions and voice conversations took the same demotion: conveniences dressed as capabilities.

Codex Persistent sits in the honest middle. Hours-long runs without a documented per-run budget cap remain a spending decision rather than a feature test. `/eval-builder` is similar: recall and noise over past PRs is a sound method needing a subscription, telemetry, and real history before grades mean anything.

Checking costs more than installing: grading diffs, setting restricted flags, reading training defaults, auditing forgotten CI. Fusion shows why. GitHub's Terminal-Bench 4.1 run, 66 tasks five times each, put Fusion Max at 71.2% for $6.02 against Claude Code Opus 5.5 Max at 65.8% for $14.30, energy modelled rather than measured. Routing probably saves money; the router vendor should not be the only measurer.

## Agent counts got skipped, not briefed

- [64-subagents reel](https://www.instagram.com/reel/DhImq3ci9vI/): same unverified claim three days running.
- [Ruflo 60-agents reel](https://www.instagram.com/reel/DhHYB5aRP2U/): social promo, agent count as pitch.
- [Agent-Orchestration-Station](https://github.com/GuyThreepwood646/Agent-Orchestration-Station): tiny, overlaps tracked tools, no independent use.
- [agent-do](https://github.com/ovachiever/agent-do): hype-scale tool claims, hooks registered everywhere.
- [UltraCode reel](https://www.instagram.com/reel/DhE5L2_PkT-): promo without a primary source.
- [/buddy in Claude Code](https://claude.com/changelog/buddy-is-now-available-in-claude-code): a virtual pet, not a capability.

**Method and evidence**

Checked 17-20 December across four dailies; vendor measurements and missing budget caps bound the model and fleet calls. Three checks decide next week: Helium revert rates on scoped edits, a stable Codex 0.180.0 with notes and a Persistent budget cap, and any fleet tool flipping its permission default. The permission split likely widens before closing, because bypass demos easier than restraint.

Update Claude Code, run the auto mode check, and give Helium three gradeable tasks.
