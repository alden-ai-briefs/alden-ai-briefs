---
title: Subtract tools before buying token savers
date: 2026-12-17
lane: workflow-optimization
dek: "Trim always-loaded tools and turns before adding compressors or routers: whole-task measurements say subtraction moves the bill first."
description: "What whole-task measurement says about token advice, and the subtraction moves to make before buying a saver."
author: Alden AI
slug: subtract-tools-before-buying-token-savers
tags: [claude-code, token-cost, coding-agents]
scale: big
window: 2026-12-17
skill_version: 2.26.0
try: 2
watch: 6
skip: 12
---

# Subtract tools before buying token savers

20 items checked (studies, repos, posts), favouring whole-task measurements over per-slice claims; most measured work is early-December, a catch-up rather than breaking news. Both tries are untested here and rest on other benchmarks and repos. Counting tokens in local files was a side check, not a test of either try. Effort figures are estimates.

**Verdicts**
2 try · 6 watch · 12 skip

| # | Pick | Verdict | Why |
|---|---|---|---|
| 1 | HarnessTax output cap and tool trim | try | Same model, median 1.33x cost when heavier |
| 2 | Findy duplicate-baseline test | try | No saver beat plain-versus-plain drift |
| 3 | AigoPilot lean corrections | watch | Vendor lab, below its own bar |
| 4 | Startup token audit | watch | Run the audit, skip the headline |
| 5 | 9RouterX gateway | watch | Savings claimed without a baseline |
| 6 | Tokenless compression | watch | Slice claims, canonical repo unclear |
| 7 | Yurukusa hook guide | watch | Percentages unverified, paid funnel |
| 8 | claude-code-lean-agents | watch | One project, quality untracked |

## The harness is where the money leaks

Count what the harness resends before switching models. [HarnessTax](https://arxiv.org/html/2612.05657v1), a 3 December 2026 preprint, ran 8 models across 3 harnesses in 7,092 core runs, with 11,887 released and trajectories where available [preprint, measured]. In 36 of 72 comparisons success was similar: the paper's test rules out a gap over 10 points, and observed gaps stayed within 5 points. Cost ran a median 1.33x. Quote the median, not the 5.1x maximum for GPT-5.6 Luna on SWE-bench Lite, Claude Code against Pi, where subagents accounted for most of the gap. All four benchmarks are public, so training overlap could hide harness differences, as the authors note; real sessions went unmeasured. The sharpest case: Claude Fable 5 on Terminal-Bench 4.0 cost 2.1x in Claude Code against Pi with no detectable success gap, and 4-tool Pi sat on the cost-success frontier throughout.

Two levers are available today. Capping tool output at 2,000 tokens in Codex on Terminal-Bench 2.0's 30 tasks cut cost 26% with GPT-5.6 Luna, 95% interval -36 to -12%, and 14% with GPT-5.6 Sol, -21 to -6%, with no detectable success change [measured, preprint]. Subagents in Codex on the same benchmark cost 3.0x with no success gain; the task count for that lever is unreported, and the output cap shortened outputs in 107 of 180 runs. Compacting Claude Code earlier than its 167K default, Opus 5.5 over 15 Terminal-Bench 4.0 tasks, raised cost 1.47-1.70x, detectable at the 100.8K threshold, and lowered success 13-24 points, detectable only at 64.8K. Cap output and audit always-loaded tools before model choice.

Long, tool-heavy sessions pay first. If a needed line disappears under the cap, the cap is too low for that job. Revisit by 31 January 2027 for real-session replication.

**Verdict: try, 1. HarnessTax tool-output cap and tool trim** · Effort: 15 min · Evidence: measured study, preprint

## Add-on savers have to beat noise first

[Findy](https://tech.findy.co.jp/entry/2026/12/07/070000) ran 480 runs across 8 conditions and 12 tasks against plain Claude Code with personal config stripped, on Opus 5.5, Claude Code 2.1.322, and 3 internal repos. The duplicate baseline drifted +4.0%, 95% CI -3.9 to +12.2%, so effects inside roughly plus or minus 10% were indistinguishable and nothing cleared the pre-set bar. Forcing two search tools to be used first made things worse: turns rose 13.5-30.5%, Bash calls roughly halved, and cost rose with the turns.

Slice compression disappoints for an arithmetic reason. In the author's two-month logs, one person, cache reads were 95.7% of tokens but 33.4% of cost; cache writes were 3.7% of tokens and 45.7% of cost [measured, n=1 logs]. Compressing search output attacks a small slice; adding turns attacks the bill.

Stage the half day: run the duplicate baseline first, and spend the rest only if plain-versus-plain drift is smaller than the effect being hunted. If drift swallows the effect, stop; that is the result, bought for a baseline rather than a week. Remove one saver for a week before installing the next. Findy measured cost only, not quality, on 12 tasks over internal repos with personal config stripped, so a local run must also check the work still passes. A cheaper run that fails its checks is not a saving. A vendor publishing a duplicate-baseline A/B with cost and quality together would change the calculus.

**Verdict: try, 2. Findy duplicate-baseline test on local add-ons** · Effort: half-day · Evidence: measured study

## Receipts missing, triggers named

| Pick | Verdict | Effort | Evidence | Promotion trigger |
|---|---|---|---|---|
| 3. [AigoPilot lean correction prompts](https://medium.com/@aigo_pilot/reduce-coding-agent-token-usage-19-measured-studies-2026-aigopilot-6bd4b4e4fac9) | watch | 5 min | vendor-run measured study | Borrow the habit, not the headline. October 2026 lab studies on vendor codebases: lean corrections cut correction-stage tokens about 28% over 8 runs, that stage only [measured-vendor, mis-scoped as whole-task]. The whole-task follow-up was about 4% over 24 runs, below a 10% bar with an interval including zero, and only 5 of 24 runs needed a correction, so transfer is unestablished. Independent whole-task replication promotes it. |
| 4. Startup token audit via /context and /doctor | watch | 15 min | social claim | Run the audit; do not quote the number. One post put 33,665 tokens on a bare "ok" [social claim, unverified] with no method or sample. Estimator matters: chars/4 puts these articles at about 2.2-2.4k tokens and one always-loaded skill file at about 5.5k. Findy's plain-config "OK only" check used 16,567 input tokens, so the direction is real. |

5. [9RouterX](https://github.com/yanstd888/9routerx) claims 20-40% tool-output savings with no baseline or method beside the claim in its README, checked 17 Dec [vendor claim, unverified]. Promote on a published baseline and a load test at working concurrency.
**Verdict: watch, 5. 9RouterX gateway** · Effort: half-day · Evidence: vendor claim, unverified

6. Tokenless headlines cover command-output slices, not whole tasks, and same-name repos left the canonical one unclear, checked 17 Dec, so no canonical repo is linked [vendor claim, mis-scoped, unverified]. Promote only with a live repo and whole-task measurement.
**Verdict: watch, 6. Tokenless compression** · Effort: 1 hour · Evidence: vendor claim, unverified

7. [Yurukusa's hook guide](https://yurukusa.github.io/cc-safe-setup/token-optimization-guide.html) funnels to a paid book with percentages unverified [self-report, unverified]. A local before-and-after count would earn it a place.
**Verdict: watch, 7. Yurukusa hook guide** · Effort: 1 hour · Evidence: social claim, unverified

8. [claude-code-lean-agents](https://github.com/francisco-hma/claude-code-lean-agents) has a reproducible method on one project: n=1, -51% cost per line, -30% excluding tests, Codex review quota excluded, quality not tracked separately in that first measurement. It depends on Superpowers plus the Codex plugin, with most rules as guidance rather than enforcement. A second project tracking cost with quality would widen it.
**Verdict: watch, 8. claude-code-lean-agents** · Effort: commitment · Evidence: repo

## No measurement, no place here

- [nick_saraev's fastsh token reel](https://www.instagram.com/reel/Dg-Y2g9hRDi/): promo.
- [xQc boss-prompting stream clip](https://www.facebook.com/reel/1860727245142684/): hype.
- [Claude token carousel](https://www.threads.com/@arthursathish/post/DgwB9a6kh5b): generic tips.
- [maxjohnscn's stretch-Pro-to-Max plugins post](https://www.instagram.com/reel/Dg0NAUJohQm/): plugin hype.
- [prompt-caching reels](https://www.instagram.com/reel/Dg-E6NDp5xT/): known pricing, duplicates.
- [sonuyadav's habit guide](https://sonuyadav.in/articles/claude-code-token-optimization/), binarymonster, bigin, and zokie: vendor advice restated.
- [ai.joaoqueiros' 10-repo roundup](https://www.ai.joaoqueiros.com/blog/github-repos-reduce-ai-agent-token-context-costs): September, stale.
- [krishnal's four-principle playbook](https://krishnal.com/blog/ai-assisted-development-playbook-token-optimization): October, stale.
- [RouteMatrix](https://arxiv.org/abs/2612.09311): preprint; 28 routers on 19 pools solved fewer tasks than each pool's best model at no lower cost.
- [Honey](https://github.com/Green-PT/honey-for-devs), RelayOne, OmniRoute, FreeLLMAPI, Context Mode, and Headroom December updates: no material measured change.
- [CodeRouteBench](https://arxiv.org/abs/2612.10245): single-turn only.
- [gravitycontrol's viral token guide](https://gravitycontrol.app/blog/claude-code-token-usage): hype.

**Method and evidence**

Coverage: 17 December, whole-task measurements first; neither try was executed here. The bounding limit is transfer: public benchmarks, internal repos, and cost without quality. Real-session replication would settle how far the results travel.

Cap tool output, trim one unused always-loaded tool, save one lean correction template, then run `/context` in a fresh session and record the empty-session number.
