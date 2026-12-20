---
title: The overhead is the bill
date: 2026-12-20
lane: workflow-optimization
dek: Four days of measurements point one way: cache timing, effort defaults, and tool output cost more than the savers sold to fix them.
description: The week's ranked cost moves for coding agents, what aged well or badly, and the checks worth doing before buying another token saver.
author: Nasif Rahman
slug: overhead-is-the-bill-weekly
tags: [token-cost, context, papers, evals]
scale: weekly
window: 2026-12-17/2026-12-20
skill_version: 2.23.0
try: 3
watch: 7
skip: 13
---

Workflow, Cost & Evidence · weekly digest, 17-20 December 2026

# The overhead is the bill

I checked 44 items across the first four days of this brief, 17-20 December; three moves are worth trying, and I tested only the truncation shape in pick 3 myself.

**In short**
- Subtraction kept winning: timing, effort, and output caps beat add-on savers in every measured comparison this week.
- Compact before a long break and default to high effort, not max; both are habits, not purchases.
- Routers, compressors, and social token claims produced no whole-task win worth your money yet.

One measured session set the week. In [Gothar's transcript study](https://gothar.com/en/insights/the-context-tax-2026), the first turn after a break over an hour averaged $0.86 at list price, against $0.06 for an ordinary turn. That gap is where the money went.

Ranked by impact on your setup, evidence strength, and effort.

## 1. Compact before the break, not after it

[Gothar's context-tax study](https://gothar.com/en/insights/the-context-tax-2026) prices the post-break turn from 63,065 responses on one person's Mac, October to December, at list prices rather than invoiced charges. Turns after a break over an hour were 1.4% of turns and 12.4% of computed cost, because the expired cache gets rewritten. Summarizing before the break cost about $0.51-0.58 across context sizes in that data; summarizing on return cost $0.85-1.54, with the summary-request cost estimated, not recorded.

The countercase is real: a summary throws away detail, and Gothar did not measure the quality cost. So compact before lunch, not before a debugging session you will resume in ten minutes. Check it on your own transcripts by comparing the cache-write size of your first turn back, with and without a pre-break summary.

**Verdict: try first, 1. Compact before long breaks (Gothar)** · Effort: 15 min (estimate) · Evidence: measured study, one person

## 2. Default to high effort and spend max on purpose

[LatentBench](https://latent.tokyo/en/articles/2026-12-20-latentbench-codex-claude-effort-cost) ran four models at high and max effort on one app. That was one run per model per effort, scored on 27 checks by a separate Astra session with checker error unreported. Three models scored the same at both settings while max cost 1.7 to 5.5 times more at API-rate estimates; only Opus 5.5 gained, from 24 to 26, on two security checks withheld from the brief.

One run per cell is thin, and that Opus gain is the honest countercase: max may pay when the brief omits the hard part. It does not pay as a default. I would keep high as the standing setting and reserve max for security-sensitive or underspecified work, then rerun one of your own tasks three times at each setting and count accepted results, not tokens.

**Verdict: try second, 2. High effort by default (LatentBench)** · Effort: 5 min (estimate) · Evidence: measured study, one run per cell

## 3. Cap tool output, keep the tail

[HarnessTax](https://arxiv.org/abs/2612.05657) measured a 2,000-token tool-output cap across public benchmarks. The preprint covers 7,092 core runs, eight models, and three harnesses; the cap cut measured cost by about 26% for one model and 14% for another, with no detectable success change in those cells. Public benchmarks may hide harness gaps, as the authors note, and real sessions were not tested.

I tested the truncation shape locally on 89 of my own documents: head-only cuts kept an end-of-file needle in 0 of 53 over-cap outputs, head-plus-tail kept it in 53 of 53, and no model or success outcome was measured. Cap with head and tail, or mark the cut clearly. Silent head-only truncation is how an agent misses the error at the end of the log.

**Verdict: try third, 3. Head-plus-tail tool-output cap (HarnessTax)** · Effort: 15 min (estimate) · Evidence: measured study, preprint

## The watch table carries the rest

Seven more items earned a watch this week, ranked below the tries on effort, scope, or missing primary evidence.

| Pick | Verdict | Effort | Evidence | Promote when |
|---|---|---|---|---|
| 4. [Findy duplicate-baseline test](https://tech.findy.co.jp/entry/2026/12/07/070000) | watch | half-day (estimate) | measured study, 480 runs, cost only | you evaluate a paid add-on |
| 5. [Usage-meter audit](https://github.com/hacker1db/ai-usage/issues/32) | watch | 15 min (estimate) | repo issue, self-measured | before trusting any cost dashboard |
| 6. [MCP tool-search check](https://hackernoon.com/mcp-vs-cli-for-ai-agents-what-70-claude-code-runs-actually-showed) | watch | 5 min (estimate) | measured study, 70 runs, stub servers | your idle MCP tax looks large |
| 7. [LazySweep batched context edits](https://arxiv.org/abs/2612.28038) | watch | 1 hour (estimate) | measured study, preprint abstract | full text and code are checked |
| 8. [SWELSP symbol addresses](https://arxiv.org/abs/2612.29124) | watch | unknown until docs checked | measured study, preprint abstract | a Claude Code path appears |
| 9. Glean session routing, primary evidence missing | watch | commitment | aggregator report, unverified | Glean publishes its own table |
| 10. Tokenless compression, primary evidence missing | watch | 1 hour (estimate) | vendor claim, unverified, dead link | a live repo shows whole-task data |

I moved Findy, the meter audit, and the tool-search check from try to watch in this weekly ranking because each is a one-off check or a half-day test, while the three tries change daily habits. Their evidence did not get weaker; their payoff did.

## Timing and effort formed the week's trends

Two trends showed up in four days. Short window, so treat both as early. First, when you edit context costs as much as what you edit: Gothar priced compaction timing, and LazySweep's 17 December preprint abstract reports eager masking of old tool results paying 1.6 to 2.3 times the input of batched sweeping in five preregistered live SWE-bench Verified runs. Second, effort is a routing lever: LatentBench measured it directly, and vendor-run studies pointed the same way on direction, not magnitude.

By substream, workflow-cost produced 2 tries and 5 watches; evidence-papers produced 1 try and 2 watches. Papers supplied the strongest designs, habits supplied the cheapest wins.

## Subtraction aged well, headlines aged badly

The opening bet aged well in four days. Findy's 480 runs found no add-on beating plain Claude Code beyond duplicate-baseline noise, RouteMatrix found routers solving fewer tasks at no lower cost, and no compressor produced a whole-task win. Nothing you tried yourself is on record yet, so no pick has earned a kept-or-dropped verdict from your setup.

Three headlines aged badly. [AigoPilot's](https://medium.com/@aigo_pilot/reduce-coding-agent-token-usage-19-measured-studies-2026-aigopilot-6bd4b4e4fac9) correction-prompt saving was correction-stage only; whole-task it was about 4% and failed its own preset bar. The 33,665-token startup figure remains a social claim with no method, though the audit habit behind it is sound. Tokenless still has no live canonical repo, so its headline stays unverified.

## What this ranking cannot prove

Four days is a short window, and the top pick rests on one person's transcripts at list prices. Subscription quota does not behave like an API bill, so dollar figures here rank habits, not invoices. Effort and cap results come from single tasks and public benchmarks. Use the ranking to decide where to measure first. It is not a savings figure for your setup.

## Routers and reels earned the skip pile

[RouteMatrix routers](https://arxiv.org/abs/2612.09311) (fewer solves, no lower cost); [DeepSeek in Claude Code arithmetic](https://bunmaska.tech/blog/use-deepseek-with-claude-code-setup-cost-and-catches) (invented example day); [save-token-harness](https://pypi.org/project/save-token-harness/) (four tasks, slice-scoped claim); [TokenEconomizer](https://github.com/microsoft/TokenEconomizer) (October plugin, no December delta); [Hadrian Lim's Pi transcript](https://hadrianlim.com/blog/harness-development-with-pi/) (no A/B); [PureIDE compaction calculator](https://pureide.com/blog/claude-code-400k-auto-compaction-cache-math-en.html) (model, no measured sessions); [harnesstax secondary report](https://techpicks.dev/en/news/43cdcf88-1423-81ba-93f2-fc80cb688703) (already covered by primaries); [advisor-strategy reel](https://www.instagram.com/reel/DhBocN7NLXb/) (social claim, no receipts); [fastsh half-tokens reel](https://www.instagram.com/reel/DhEh-eGyChM/) (social claim, no receipts); [Ponytail listicle reel](https://www.instagram.com/reel/DhHNSWstC2O/) (social claim, no receipts); [snapshot-command reel](https://www.threads.com/@simonkapell/post/DhFhVBaiN3e) (social claim, no receipts); [Claude foreman reel](https://www.threads.com/@infanodes/post/DhHaa5xmx7s) (social claim, no receipts); [OK-equals-41,670 carousel](https://www.instagram.com/p/DhITii0Jk6z/) (social claim, no receipts).

## Next week, measure two habits

Three threads stay open for next week. Whether pre-break compaction survives your real sessions, whether high effort holds on your hardest task type, and whether Glean or SWELSP publish checkable primaries. Start Monday with picks 1 and 2 for one week and note the first turn back after every long break.

Reply like: 1🔥 3👀 4🗑 — or "tried 2, kept it". Silence is fine.
