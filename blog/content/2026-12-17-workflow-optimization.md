---
title: Subtract tools before buying token savers
date: 2026-12-17
lane: workflow-optimization
dek: "Trim always-loaded tools and turns before adding compressors or routers: whole-task measurements say subtraction moves the bill first."
description: "What whole-task measurement says about token advice, and the subtraction moves to make before buying a saver."
author: Nasif Rahman
slug: subtract-tools-before-buying-token-savers
tags: [claude-code, token-cost, coding-agents]
try: 2
watch: 6
skip: 12
---

Workflow & Optimization · 17 December 2026

# Subtract tools before buying token savers

**In short**
- HarnessTax (preprint, public benchmarks; try untested by me): same model, median 1.33x cost in a heavier harness, similar success.
- Findy's 480-run A/B (cost only, internal repos): no add-on saver beat plain Claude Code; duplicate baseline drifted +4%.
- Cheapest first move: subtract. Cap tool output, remove unused tools, then consider a saver.

The two tries are the article; watches are receipts for claims you were about to buy. I checked 20 studies, repos, and posts, favouring whole-task measurements over per-slice claims; most measured work is early-December, a catch-up, not breaking news. Both tries are untested by me, on other people's benchmarks and repos: treat each as a test for your setup, not a saving shown there. Counting tokens in my files was a side check, not a test of either try. Efforts are estimates.

## The harness is where the money leaks

Start with HarnessTax: count what your harness resends before switching models. The plain version: the same model cost more in a heavier harness at similar success; the numbers below say by how much, and where. [HarnessTax](https://arxiv.org/html/2612.05657v1) (3 Dec 2026, preprint; full text, §1) ran 8 models across 3 harnesses in 7,092 core runs (11,887 released, with trajectories where available) (preprint, measured). In 36 of 72 comparisons success was similar — the paper's test rules out a gap over 10 points, and observed gaps were within 5 points — while cost ran a median 1.33x (preprint): quote that median, not the 5.1x maximum (GPT-5.6 Luna on SWE-bench Lite, Claude Code vs Pi, with Claude Code's subagents accounting for most of it). All four benchmarks are public, so training overlap could hide harness differences, as the authors note; real sessions went unmeasured. Sharpest case: Claude Fable 5 on Terminal-Bench 4.0 cost 2.1x in Claude Code versus Pi, no detectable success gap; 4-tool Pi sat on the cost-success frontier throughout.

Two levers are yours today, from the preprint version cited above. Capping tool output at 2,000 tokens in Codex on Terminal-Bench 2.0's 30 tasks cut cost 26% with GPT-5.6 Luna (95% interval −36 to −12%) and 14% with GPT-5.6 Sol (−21 to −6%), with no detectable success change (§8.3; measured, preprint). Subagents in Codex on Terminal-Bench 2.0 cost 3.0x with no success gain (task count for that lever unreported here; the output cap above shortened outputs in 107 of 180 runs); compacting Claude Code earlier than its 167K default (Opus 5.5, 15 TB4 tasks) raised cost 1.47-1.70x (detectable at the 100.8K threshold) and lowered success 13-24 points (detectable only at 64.8K) (§8.4). Cap output and audit always-loaded tools before model choice.

Long, tool-heavy sessions pay first; a harness exposing few tools has little left to subtract. Your check is the capped run itself: if the line you needed disappears, the cap is too low for that job, whatever the median says. I will revisit this verdict by 31 January 2027, looking for the real-session replication that would settle how far the benchmark result travels.

**Verdict: try, 1. HarnessTax tool-output cap and tool trim (untested by me)** · Effort: 15 min (estimate) · Evidence: measured study, preprint, public benchmarks

## Add-on savers have to beat noise first

Findy's duplicate baseline is the bar a saver must beat. Plainly: no saver cleared the bar set above plain-versus-plain drift. [Findy](https://tech.findy.co.jp/entry/2026/12/07/070000) ran 480 runs across 8 conditions and 12 tasks against plain Claude Code with personal config stripped (Opus 5.5, Claude Code 2.1.322, 3 internal repos). The duplicate baseline itself drifted +4.0% (95% CI -3.9 to +12.2%), so effects inside roughly plus or minus 10% were indistinguishable, and nothing cleared the pre-set bar. Forcing the two search tools to be used first made things worse: turns rose 13.5-30.5% (Bash calls roughly halved) and cost rose with them.

Why slice-compression disappoints: in the author's two-month logs (one person), cache reads were 95.7% of tokens but 33.4% of cost; cache writes 3.7% of tokens, 45.7% of cost (measured, n=1 logs). Compressing search output attacks a small slice. Adding turns attacks you.

Stage the half day: run the duplicate baseline first, and only spend the rest if plain-versus-plain drift is smaller than the effect you are hunting. If drift swallows it, stop there; that is the result, and it cost a baseline, not a week. Remove one saver for a week before installing the next. Because Findy measured cost only, not quality, on 12 tasks over its internal repos with personal config stripped (an author-side dataset), your run also has to check the work still passes your own checks; a cheaper run that fails them is not a saving. A vendor publishing its own duplicate-baseline A/B, cost and quality together, would change that calculus.

**Verdict: try, 2. Findy duplicate-baseline test on your add-ons (untested by me)** · Effort: half-day (estimate) · Evidence: measured study

## Lean corrections and the startup audit, by trigger

| Pick | Verdict | Effort | Evidence | Why watch / promotion trigger |
|---|---|---|---|---|
| 3. [AigoPilot lean correction prompts](https://medium.com/@aigo_pilot/reduce-coding-agent-token-usage-19-measured-studies-2026-aigopilot-6bd4b4e4fac9) | watch | 5 min (estimate) | vendor-run measured study | Borrow the habit, not the headline. AigoPilot's October 2026 lab studies, own codebases: lean corrections cut correction-stage tokens about 28% over 8 runs (that stage only) [measured-vendor; mis-scoped as whole-task]; whole-task follow-up about 4% over 24 runs, below its 10% bar with an interval including zero (only 5 of 24 runs needed a correction), so transfer is unestablished [measured-vendor]. Independent whole-task replication promotes it. |
| 4. Startup token audit via /context and /doctor | watch | 15 min (estimate) | social claim | Run the audit; do not quote the number. One post put 33,665 tokens on a bare "ok" [social claim, unverified], no method or sample. Fresh session, `/context`, `/doctor`, trim what loads daily and goes unused. Estimator matters: chars/4 puts these articles at about 2.2-2.4k tokens, one always-loaded skill file at about 5.5k. Findy's plain-config "OK only" check used 16,567 input tokens, so the direction is real. |

Neither number is quotable as a whole-task saving (checked 17 Dec).

## What is on the bill, unproven

Each watch below is missing the receipt that would promote it.

**Gateway savings?** [9RouterX](https://github.com/yanstd888/9routerx) claims 20-40% tool-output savings with no baseline or method beside the claim in its README (checked 17 Dec) [vendor claim, unverified]. Promote on a published baseline and a load test at your concurrency.

**Verdict: watch, 5. 9RouterX gateway** · Effort: half-day (estimate) · Evidence: vendor claim, unverified

**Compression headline?** Tokenless headlines I found cover command-output slices, not whole tasks, and same-name repos left the canonical one unclear to me (checked 17 Dec; no canonical repo linked here) [vendor claim, mis-scoped, unverified]. Promote only with a live repo and whole-task measurement.

**Verdict: watch, 6. Tokenless compression** · Effort: 1 hour (estimate) · Evidence: vendor claim, unverified, no canonical repo found

**Hook percentages?** [Yurukusa's hook guide](https://yurukusa.github.io/cc-safe-setup/token-optimization-guide.html) funnels to a paid book; percentages unverified [self-report, unverified]. Your own before/after count would earn it a place.

**Verdict: watch, 7. Yurukusa hook guide** · Effort: 1 hour (estimate) · Evidence: social claim, unverified

**Lean agents?** [claude-code-lean-agents](https://github.com/francisco-hma/claude-code-lean-agents): reproducible method, but one project (n=1, −51% cost per line, −30% excluding tests, Codex review quota excluded), quality not tracked separately in that first measurement, and it depends on Superpowers plus the Codex plugin with most rules guidance, not enforcement. A second project tracking cost with quality would widen it.

**Verdict: watch, 8. claude-code-lean-agents** · Effort: commitment (estimate) · Evidence: repo

## Subtraction can hide needed lines

Capped output can hide the line you needed; a removed tool is missing when needed. One study is a preprint on public benchmarks, one measured cost without quality, one is a vendor lab. The pattern is consistent but young: resent context and turns dominate. One batch, not an industry verdict.

## No measurement, no brief — names only, skim past

[nick_saraev's fastsh token reel](https://www.instagram.com/reel/Dg-Y2g9hRDi/) (promo); [xQc boss-prompting stream clip](https://www.facebook.com/reel/1860727245142684/) (hype); [Claude token carousel](https://www.threads.com/@arthursathish/post/DgwB9a6kh5b) (generic tips); [maxjohnscn's stretch-Pro-to-Max plugins post](https://www.instagram.com/reel/Dg0NAUJohQm/) (plugin hype); [prompt-caching reels](https://www.instagram.com/reel/Dg-E6NDp5xT/) (known pricing, duplicates); [sonuyadav's habit guide](https://sonuyadav.in/articles/claude-code-token-optimization/) with binarymonster, bigin, and zokie (vendor advice restated); [ai.joaoqueiros' 10-repo roundup](https://www.ai.joaoqueiros.com/blog/github-repos-reduce-ai-agent-token-context-costs) (September); [krishnal's four-principle playbook](https://krishnal.com/blog/ai-assisted-development-playbook-token-optimization) (October, stale); [RouteMatrix](https://arxiv.org/abs/2612.09311) (preprint: 28 routers on 19 pools solved fewer tasks than each pool's best model at no lower cost; promote on a pool-specific win); [Honey](https://github.com/Green-PT/honey-for-devs), RelayOne, OmniRoute, FreeLLMAPI, Context Mode, and Headroom December updates (no material measured change); [CodeRouteBench](https://arxiv.org/abs/2612.10245) (single-turn); [gravitycontrol's viral token guide](https://gravitycontrol.app/blog/claude-code-token-usage) (hype).

The startup token audit and AigoPilot lean corrections earn a watch, not a try: a social headline number, and a vendor-lab result below its own bar.

Do this first, in order: cap tool output and trim one unused always-loaded tool, save one lean correction template, then run `/context` in a fresh session and write down your empty-session number. That number is yours and worth more than any post.

