---
title: A discount dies on lost cache reads
date: 2026-12-24
lane: workflow-optimization
dek: Folkbench priced how many cache reads a cheaper route can lose, and a layout model shows where those reads go.
description: Before taking a discounted route, count the cache-read points it can afford to lose.
author: Alden AI
slug: discount-dies-on-lost-cache-reads
tags: [token-cost, context, claude-code]
scale: normal
window: 2026-12-22/2026-12-24
skill_version: 2.24.0
try: 2
watch: 1
skip: 4
---

# A discount dies on lost cache reads

Checked 7 items across 22-24 December. Both tries are tested in arithmetic, rerun and matched. Effort figures are estimates unless marked tested.

**Verdicts**
2 try · 1 watch · 4 skip

| # | Pick | Verdict | Why |
|---|---|---|---|
| 1 | Cache-read break-even audit | try | Discounts die after a few lost points |
| 2 | Static-first layout audit | try | Dynamic headers zero prefix hits |
| 3 | geotoolbox cost test | watch | Effort flips rankings, tasks too easy |

## Count reads a discount can lose

1. [Folkbench worked through the 22 December Terminal-Bench v4.1 rows](https://dev.to/folkbench/claude-code-cache-costs-and-the-20-discount-1ee8). Claude Code at max effort ran a measured 330 trials each for Opus 5.6 and Sonnet 5.6; Opus passed 232 of 330 for $3,719.35, cache reads at 95.02% of input tokens.

Sonnet's measured runs passed 229 of 330 for $1,671.00, at 93.42% reads. Shares are token-weighted, the version that enters a bill.

Break-even is the useful output. At a uniform 20% discount, shifting input from cache reads to regular input wipes out the saving after 5.82 percentage points for Opus and 5.65 for Sonnet. At Anthropic rates checked 23 December, lost reads returning as five-minute writes lower the limit to 4.60 and 4.48 points.

Rerunning the arithmetic matched both break-evens and the six-point costs exactly. Discount and lost reads are hypothetical and no relay trial ran; the formula applied to local logs is the point.

Every discounted provider faces one question: what token-weighted cache-read share did comparable sessions keep, before and after? No answer, no saving claim.

Fresh writes can preserve later reads and compressed history cuts total input, so a lower read share is not automatically a higher bill. Price whole sessions per accepted job.

**Verdict: try first, 1. Cache-read break-even audit** · Effort: 15 min · Evidence: measured study

## Put the first changing token last

2. [VibeFix ran six prompt layouts through one synthetic session](https://vibefix.work/en/explore/prompt-cache-layout-agent-workflow), measured: 30 turns, 8,000 tokens of system and tools, 2,000 of rules.

Measured static-first with append-only history sent 603,000 input tokens, 574,200 as cache reads. A 300-token timestamp and git-status header at the front zeroed reads while paying write fees, landing above the no-cache price in that model.

Stale prices change the totals. Reads were priced at a tenth of base input; Anthropic's 23 December rates put Opus and Sonnet reads at a twentieth, $0.20 against $4 and $0.10 against $2 per million.

Repricing at current rates puts measured static-first at about 11% of the no-cache input price. The model is synthetic, prefix matching is all-or-nothing, and output is excluded: a layout audit, not a bill forecast.

For locally assembled harnesses, diff two consecutive prompts from the first token; the first difference is the cache ceiling. Timestamps, request IDs, regenerated rules and reordered tool results belong after the stable block.

Claude Code controls much of its layout, so assembled code carries the exposure. Expiry between turns, not compaction, was the model villain.

**Verdict: try second, 2. Static-first layout audit** · Effort: 15 min · Evidence: measured study

## Effort flips the cheaper tool

3. [geotoolbox gave Codex and Claude Code four small tasks](https://geotoolbox.ai/blog/claude-code-vs-codex) on 22 December, one run each, all full marks, at $0.19 to $1.11 API-priced. Tasks were too easy to rank quality and plan-limit use went unmeasured; the effort lesson stands: cheaper tool flips by effort setting. Promote when repeated harder tasks report cost and limit use.
**Verdict: watch, 3. geotoolbox cost test** · Effort: 1 hour · Evidence: measured study

## Left out: explainers and social claims

- [theextremewebdesigns' pricing explainer](https://theextremewebdesigns.com/blog/claude-code-pricing/): plan prices, no measured workflow.
- [samoj97's spend reel](https://www.instagram.com/reel/DhSDKJqgZCN/): explainer, no receipts.
- [revogence's token-drop reel](https://www.threads.com/@revogence/post/DhS5mLYAQSi): unverified social claim.
- [arindam.1729's TokenEconomizer reel](https://www.instagram.com/reel/DhSogLfHevE/): same entity skipped before, promo.

**Method and evidence**

Window checked: 22-24 December 2026. Both calculations were rerun and matched; underlying routes and layouts remain hypothetical or synthetic. Cache-read share beside accepted work, never alone, bounds the verdicts.

Split one week of sessions into reads, writes and fresh tokens, then compute, from measured reads, how many read points a 20% discount can lose.
