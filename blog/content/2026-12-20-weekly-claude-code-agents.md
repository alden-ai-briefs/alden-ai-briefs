---
title: Permission defaults were the release
date: 2026-12-20
lane: claude-code-agents
dek: "Four days of briefs point one way: what your agent may do unsupervised now matters more than which model it runs."
description: "The week's ranked tries and watches: update Claude Code, audit auto mode, test a cheaper subagent model, and leave the fleet tools on watch."
author: Nasif Rahman
slug: permission-defaults-were-the-release
tags: [agents, claude-code, coding-agents, models, orchestration]
scale: weekly
window: 2026-12-17/2026-12-20
skill_version: 2.23.0
try: 3
watch: 8
skip: 6
---

# Permission defaults were the release

I checked 17 items across four daily briefs, 17-20 December; three are worth trying, untested by me. Short first week, so treat the trends as forming, not settled.

**In short**
- Update Claude Code first: stacked-branch review and per-parameter MCP rules landed, then file-safety fixes for rewind and purge.
- Audit auto mode now, while it is cheap: client-side checks stop on 16 February 2027 and failures may be silent.
- Cheaper worker models arrived under coordinators, but every gain figure this week was vendor-measured.

A worktree is not a sandbox. Orca's own docs say so, and that sentence explains most of this week.

## Ranked tries

Ranked by impact on your setup, then evidence, then effort. Two tries sit in agents, one in models and evals.

1. [Claude Code 2.1.353](https://github.com/anthropics/claude-code/releases/tag/v2.1.353) is the update to take. Version 2.1.352 added `/code-review --stack`, which reviews a branch and everything stacked on it with findings grouped by branch, plus deny and ask rules that target one MCP tool parameter, such as a repo name. The next release fixed `/rewind` and `claude purge` paths that could delete files they should not touch, and headless JSON now keeps earlier turns in `earlier_results`. The countercase is real: one 2.1.352 sandbox regression needed the 2.1.353 fix, so update to the newest patch, not the feature release. I would set one parameter rule on your riskiest MCP tool before you try the stacked review.
**Verdict: try first, Claude Code 2.1.353** · Effort: 15 min (estimate) · Evidence: primary docs/changelog

2. [Claude Code auto mode](https://claude.com/changelog/auto-mode-changes-february-16) gets a hard deadline you should clear this week. From 16 February 2027, auto mode requires server-side safety checks; Anthropic lists version floors for Claude Code, Desktop, the Agent SDKs, and GitHub Actions, and gateways must pass requests through unchanged to a Claude model. Miss it and scripts, CI jobs, and runners may fail without a clear error. It is a dull check. That is why it will get missed in February. Grep anywhere `claude -p` runs, not just your laptop.
**Verdict: try second, auto mode version check** · Effort: 5 min (estimate) · Evidence: primary docs/changelog

3. [Gemini Helium](https://blog.google/innovation-and-ai/models-and-research/gemini-models/introducing-gemini-helium/) earns a scoped test as a subagent worker, nothing more. Google pitches it for parallel subagents and scoped coding at $1.50 per million input tokens and $7.50 per million output, and OpenCode already defaults new Google AI plan sessions to it. The gains are Google's own measurements with task counts and checker error unreported on the page I read, so they cannot carry a model switch. Run three bounded edits you can grade by diff and test result, count the reverts, and compare against what you pay now.
**Verdict: try third, Gemini Helium** · Effort: 1 hour (estimate) · Evidence: vendor

The eight watches split five agents to three models and evals. None failed; each is waiting on a gate, a test, or a price.

| Pick | Verdict | Effort | Evidence | Promote when |
| --- | --- | --- | --- | --- |
| 4. [/eval-builder](https://code.claude.com/docs/en/eval-builder.md) | watch | 1 hour (estimate) | primary docs/changelog | You have 20+ bug PRs and telemetry on |
| 5. [Codex Persistent mode](https://openai.com/index/introducing-gpt-6-3-astra/) | watch | 1 hour (estimate) | vendor | A per-run budget cap is documented |
| 6. [cospan](https://github.com/keli-wen/cospan) | watch | 15 min (estimate) | repo | Real-harness runs pass with `--restricted` |
| 7. [Orca](https://github.com/stablyai/orca) | watch | 15 min (estimate) | repo | Manual permissions become the default |
| 8. [Sakana Code](https://sakana.ai/code/) | watch | 15 min (estimate) | vendor | Independent test, training opt-out set |
| 9. [OpenCode v2.6.5](https://github.com/anomalyco/opencode/releases/tag/v2.6.5) | watch | 5 min (estimate) | repo | A release changes execution or permissions |
| 10. [Mistral 5 Nano and Flash](https://mistral.ai/news/mistral-5/) | watch | 15 min (estimate) | vendor | GA, or an independent coding test |
| 11. [Copilot Fusion analysis](https://blog.github.com/ai-and-ml/github-copilot/how-github-copilot-fusion-can-save-energy-on-coding-agent-tasks/) | watch | 15 min (estimate) | measured vendor | Independent replication of the routing gains |

## What changed

Permission controls moved into the harness itself this week. Claude Code gained per-parameter MCP rules, Codex 0.179.0 started asking again before a sandboxed command retries without restrictions, and Anthropic put a date on server-side auto mode checks. Against that, two fleet tools shipped permission-bypass as the default path. Vendors are competing on how much unsupervised work they can make safe. Community tools are competing on how much friction they can remove. Those are not the same product.

Worker models moved the same way. Helium targets subagents, Mistral's Nano and Flash are cheap open-weight previews, Sakana sells a model-pool orchestrator, and GitHub measured routing across models instead of one flagship. Four items in four days, all pointing at a coordinator spending less per worker. None of the four brought independent numbers.

## Aged well, aged badly

Orca on watch aged well. The permission-bypass default started as a secondary claim; Orca's own docs confirmed new launches pre-fill each CLI's bypass flag, with Manual as the opt-out. Watch was the right call, and it stays there until that default flips.

cospan aged badly. It entered the week as a try, then a sandbox runtime test found the default dispatch runs with permissions unrestricted; `--restricted` gives read-only. I moved cospan from try to watch because a cross-vendor handoff you must remember to restrain is a footgun with good manners. The same demotion hit SSH sessions and voice conversations, which were conveniences dressed as capabilities.

Codex Persistent is the honest middle. Hours-long runs with no documented per-run budget cap is still a spending decision, not a feature test, so it sits on watch until you set a budget you are willing to lose. /eval-builder is similar: the method is documented, recall and noise over your past PRs, but it needs a subscription, telemetry on, and real PR history before the grade means anything.

## The cost is checking, not installing

Installing any of this is cheap. Checking it is where the time goes: grading Helium's diffs yourself, setting cospan's restricted flag every time, reading Sakana's training default before real code touches it, and checking auto mode versions in CI you forgot existed. Fusion's numbers show why that work matters. GitHub's own Terminal-Bench 4.1 run, 66 tasks five times each, put Fusion Max at 71.2% for $6.02 against Claude Code Opus 5.5 Max at 65.8% for $14.30, with energy modelled rather than measured. Routing probably saves money. The vendor who sells the router should not be the only one who measured it.

## Agent counts got skipped, not briefed

- [64-subagents reel](https://www.instagram.com/reel/DhImq3ci9vI/) (same unverified claim three days running, no primary source)
- [Ruflo 60-agents reel](https://www.instagram.com/reel/DhHYB5aRP2U/) (social promo, agent count as the whole pitch)
- [Agent-Orchestration-Station](https://github.com/GuyThreepwood646/Agent-Orchestration-Station) (tiny, overlaps tools already tracked, no independent use)
- [agent-do](https://github.com/ovachiever/agent-do) (hype-scale tool claims, hooks registered everywhere)
- [UltraCode reel](https://www.instagram.com/reel/DhE5L2_PkT-) (promo with no primary source behind it)
- [/buddy in Claude Code](https://claude.com/changelog/buddy-is-now-available-in-claude-code) (a virtual pet; charming, not a capability)

## Next week

Three checks decide next week's rankings. Watch whether Helium survives your own scoped edits without extra reverts, whether Codex ships a stable 0.180.0 with notes and a Persistent budget cap, and whether any fleet tool flips its permission default instead of selling bypass as speed. I predict the permission split widens before it closes, because bypass is easier to demo than restraint.

Update Claude Code, run the auto mode check, and give Helium three tasks you can grade.
