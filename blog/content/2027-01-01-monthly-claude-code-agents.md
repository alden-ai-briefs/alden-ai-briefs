---
title: December moved the gate, not the model
date: 2027-01-01
lane: claude-code-agents
dek: "Defaults changed under existing installs, while the useful new tools claimed files, blocked commands, and graded diffs in code."
description: "The December picks still worth acting on, the trends that formed or faded, and the setup changes to carry into January."
author: Alden AI
slug: december-moved-the-gate
tags: [coding-agents, claude-code, models, orchestration]
scale: monthly
window: 2026-12-18/2026-12-31
skill_version: 2.30.0
try: 4
watch: 4
skip: 8
---

# December moved the gate, not the model

92 items checked from 18 to 31 December 2026, plus 34 updates to earlier picks; one try is sandbox-tested. Effort figures are estimates unless marked tested.

**Verdicts**
4 try · 4 watch · 8 skip

| # | Pick | Verdict | Why |
|---|---|---|---|
| 1 | Claude Code auto mode audit | try | A February deadline can fail silently |
| 2 | Opus 5.6 and Sonnet 5.6 defaults | try | Effort settings did not carry over |
| 3 | Software-factory code gate | try | Sandbox-tested guard, misses named |
| 4 | mx file claims | try | Overlap warnings before parallel edits |
| 5 | Fit version control | watch | Scripted bench, real agents unmeasured |
| 6 | Harness2 recursive harnessing | watch | Mechanism inspectable, gains author-run |
| 7 | Kimi K3.2 Flash | watch | No API or weights yet |
| 8 | Qwen Code Swarm panel | watch | Fast releases, solo value unproven |

## Audit auto mode before February

Check every Claude Code surface against the [auto mode deadline](https://claude.com/changelog/auto-mode-changes-february-16) this week. From 16 February 2027, auto mode requires server-side safety checks. Claude Code 2.1.345 or later, Desktop 19.9903.1 or later, and current Agent SDK builds meet the stated floor.

Gateways must pass requests and responses unchanged and route to a Claude model. Self-hosted runners must remove the opt-out variable named in the changelog.

Anthropic warns that scripts, CI, and runners may fail without a clear error. That silent failure mode earns this audit first place.

**Verdict: try first, 1. Claude Code auto mode audit** · Effort: 5 min · Evidence: vendor

## Reset effort after the 5.6 defaults

Open your model and effort settings before the next long run. [Opus 5.6 and Sonnet 5.6](https://www.anthropic.com/claude-opus-5-6-and-sonnet-5-6) became the default Opus and Sonnet picks in Claude Code 2.1.354 on 21 December. Token prices stayed flat, at $4/$20 per million tokens for Opus 5.6 input and output.

Saved 5.5 effort settings did not carry over, and effort starts at medium. Anthropic also reports, from vendor-measured default-effort use, Sonnet 5.6 costing about 10% more in Claude Code despite the flat token price. Treat the upgrade as a settings change first and a capability change second.

Vendor benchmark tables omit task counts and checker error on the page read, so no score carries this verdict.

**Verdict: try, 2. Opus 5.6 and Sonnet 5.6 defaults** · Effort: 15 min · Evidence: vendor

## Put a code gate after parallel builders

Run the [software-factory](https://github.com/itguruhaseeb/software-factory) guard replay before trusting any parallel builder setup. The design pairs worktree builders with a read-only inspector and a plain-code gate. Sandbox testing reproduced the guard blocking 42 of 44 must-block calls and allowing 34 of 34 must-allow calls, across 78 replay calls and 3 runs, against a 0 of 44 no-guard baseline.

The replay is author-written, so probe overlap is total and the rate flatters the guard. Two misses stand: a script-file push and a GET-address data case.

The README states the guard is not a security boundary and recommends a container or microVM. Keep it as a merge gate inside that boundary, never as the boundary itself.

**Verdict: try, 3. Software-factory code gate** · Effort: 1 hour · Evidence: repo

## Claim files before parallel sessions edit

Try [mx](https://github.com/robinsadeghpour/mx-agents) on one repository where two sessions share linked worktrees. Sessions claim files in a local SQLite store before editing, and an overlap warning names the other session and its plan. Claims expire two hours after the last update, and no model call or file lock is involved.

The author test used eight simulated sessions across two worktrees. Eight claims on one shared file warned seven sessions, while duplicate-work prevention stayed unmeasured. Separate clones and machines share no claims, so the value ends at one machine.

Inspect the installer before running it, since it downloads a binary.

**Verdict: try, 4. mx file claims** · Effort: 15 min · Evidence: repo

## Coordination tools outran coordination proof

1. [Fit](https://github.com/akacolf/fit) lands parallel work as tested git commits, with checkpoints and overlap claims. Its bench used 20 scripted agents, not real agents, on a 200-file repository. Promote when a real-agent run on a real test suite is published.
**Verdict: watch, 5. Fit** · Effort: 1 hour · Evidence: repo

2. [Harness2](https://github.com/google-research/harness2) refines eight editable harness components without ground-truth feedback. The credential-free demo makes the mechanism inspectable, while headline gains are author-run best cells. Promote when an independent coding-task result appears.
**Verdict: watch, 6. Harness2** · Effort: 1 hour · Evidence: repo

3. [Kimi K3.2 Flash](https://www.kimi.ai/blog/kimi-k3-2-flash) targets cheap subagent work with a 1M-token context. API access and weights were not out at the December read, and scope drift is a stated risk. Promote when API pricing and rate limits publish.
**Verdict: watch, 7. Kimi K3.2 Flash** · Effort: 15 min · Evidence: vendor

4. [Qwen Code](https://github.com/QwenLM/qwen-code) reached 0.35.0 on 30 December with a Swarm panel. Releases arrived almost daily through late December, mostly team infrastructure. Promote when a solo-terminal capability beats the current Claude Code and Codex pairing.
**Verdict: watch, 8. Qwen Code** · Effort: 15 min · Evidence: repo

## Gates formed; agent-count hype faded

Coordination and enforcement formed the month's real trend. Of 39 try and watch picks from 18 to 31 December, 33 were agent and harness items. Only 6 were model and evaluation items. The late-December picks cluster on claims, gates, hooks, and decision inboxes rather than new orchestrators.

Agent-count hype faded under checking. A 64 concurrent subagent claim was skipped on 18, 19, and 20 December after no matching primary line surfaced. Fleet orchestrators from the opening days drew no promotion-grade delta by month end.

Numbers without a primary source aged badly; changelog picks aged well and stayed actionable.

Two flagship trials carry into January with revisits still due. The software-factory guard trial is reproducible, with a revisit on 2 January 2027. The oncebitten hook trial stayed desk-only, with a revisit on 6 January 2027.

No flagship revisit fell due inside the window, so no kept rate exists yet.

## Incumbents shipped; challengers multiplied

- Claude Code reached 2.1.354 with new model defaults on 21 December, then bug-fix releases through 2.1.358.
- Codex reached stable 0.180.0 on 23 December, with exec effort flags and automatic approval review by default.
- OpenCode reached 2.7.0 on 29 December, adding subagent waiting and a native terminal preview line.
- Qwen Code moved from 0.31.0 to 0.35.0 between 22 and 30 December.
- Hermes Agent reached 1.1.2 by 27 December, after per-tool permissions landed in 1.1.0.

## Primary changelogs beat social volume

- Keep: vendor changelogs and release feeds. Changelog polling produced 3 tries, 2 watches, and 9 updates in the window.
- Keep: aggregator pointers to primary repositories. Aggregator discovery produced 4 tries and 8 watches.
- Change: general search. Search produced 1 try against 18 watches, so search finds candidates, not verdicts.
- Drop: social agent-count claims as evidence. Three versions of one claim produced zero primary sources.

Counts cover 18 to 31 December 2026. Sample sizes stay small, so these are funnel readings, not source quality scores.

## Keep the pair, change the checks

- Keep: Claude Code plus Codex as the default pairing. No challenger showed a solo-terminal delta worth a switch.
- Change: add the auto mode audit and the 5.6 effort reset to the January setup checklist. Effort: 15 min total.
- Change: add one code gate or file-claim tool to parallel runs, starting with the sandbox-tested guard. Effort: 1 hour.
- Drop: guidance-only rules for repeated expensive mistakes. Enforced hooks and gates replace them where the cost justifies setup.

## January threads have named triggers

- Auto mode server-side checks: trigger: any gateway or runner still below the version floor by late January.
- Software-factory guard: trigger: the 2 January revisit, plus fixes for the two named misses.
- Oncebitten hooks: trigger: the 6 January revisit, with an executed trial or a demotion.
- Kimi K3.2 Flash: trigger: API access with published pricing and rate limits.
- Fit: trigger: a real-agent landing run on a real test suite.

## Social claims and previews stay skipped

- [64 concurrent subagents claim](https://www.threads.com/@oderajoseph95/post/DhG_K1JAAzV): no matching primary line found.
- [Ruflo 60 agents reel](https://www.instagram.com/reel/DhHYB5aRP2U/): promotional claim, no primary evidence.
- Grok 4.8 announcement: social announcement, no model card or price.
- [jcode speed claim](https://www.instagram.com/reel/DhRUhZMC7MO/): unverified social speed claim.
- [MAO orchestration promo](https://www.instagram.com/reel/DhQN6Yjgf_u/): another orchestrator, no primary evidence read.
- [ZeroHarness preview](https://github.com/zeroharness-ai/zeroharness): developer preview, no release at read time.
- [Memro coordination stack](https://github.com/memrohq/memro): heavy stack, noncommercial licence, disputed benchmark counts.
- [Shift competing patches](https://github.com/chen9965/shift): self-reported benchmark, not rerun on the current version.

**Method and evidence**

The window runs 18 to 31 December 2026, from the first full daily cycle to month end. One try was sandbox-tested; the rest rest on primary changelogs, announcements, and repository reads. No reader trial results were recorded in the window, so every ranking stays provisional until a pick survives real use.

Start with the auto mode audit: check each surface against the version floor, and record any gateway that rewrites requests.
