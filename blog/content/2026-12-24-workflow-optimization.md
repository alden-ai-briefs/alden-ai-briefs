---
title: A discount dies on lost cache reads
date: 2026-12-24
lane: workflow-optimization
dek: Folkbench priced how many cache reads a cheaper route can lose, and a layout model shows where those reads go.
description: Before taking a discounted route, count the cache-read points it can afford to lose.
author: Nasif Rahman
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

I checked 7 items across Dec 22-24; two are worth trying, and I tested both calculations myself.

**In short**
- Price a cheaper route by cache reads lost, not by its headline discount.
- A dynamic header first can zero prefix hits. Static content belongs first.
- Effort settings flip cost rankings, so default-versus-default comparisons mislead.

A 20% discount sounds like a saving until the route stops reusing your prefix. Then you are buying the same context back at full price, repeatedly.

## 1. Count the reads a discount can afford to lose

[Folkbench worked through the Dec 22 Terminal-Bench 4.1 rows](https://dev.to/folkbench/claude-code-cache-costs-and-the-20-discount-1ee8), where Claude Code at max effort ran 330 trials each for Opus 5.6 and Sonnet 5.6. Opus passed 232 of 330 for $3,719.35, with cache reads at 95.02% of input tokens. Sonnet passed 229 of 330 for $1,671.00, at 93.42% reads. Those shares are token-weighted, which is the only version that enters a bill.

The useful output is a break-even. At a uniform 20% discount, shifting input from cache reads to regular input wipes out the saving after 5.82 percentage points for Opus and 5.65 for Sonnet, using Anthropic rates checked Dec 23. If lost reads come back as five-minute writes, the limit falls to 4.60 and 4.48 points. I reran the arithmetic myself and matched both break-evens and the six-point costs exactly. The discount and the lost reads are hypothetical, and Folkbench ran no relay trial. That is fine. Their route is not the point. Their formula, run on your own logs, is.

I'd ask every discounted provider one question first: what token-weighted cache-read share did sessions like mine keep, before and after? No answer, no saving claim. The countercase is real too. A fresh write can preserve later reads, and compressing history cuts total input, so a lower read share is not automatically a higher bill. Price the whole session per accepted job.

**Verdict: try first, cache-read break-even audit** · Effort: 15 min (estimate) · Evidence: measured study

## 2. Put the first changing token last

[VibeFix ran six prompt layouts through one synthetic session](https://vibefix.work/en/explore/prompt-cache-layout-agent-workflow). It ran 30 turns, with 8,000 tokens of system and tools and 2,000 of rules. Static-first with append-only history sent 603,000 input tokens, 574,200 of them cache reads. A 300-token timestamp and git-status header at the front zeroed the reads and still paid write fees, landing above the no-cache price in their model.

Their prices are stale, and it matters. They priced reads at a tenth of base input. Anthropic's Dec 23 rates put Opus and Sonnet reads at a twentieth, $0.20 against $4 and $0.10 against $2 per million. I repriced their totals at the current rate: static-first falls to about 11% of the no-cache input price, not their higher figure. The model is synthetic, prefix matching is treated as all-or-nothing, and output is excluded. Treat it as a layout audit, not a bill forecast.

For your own harnesses, diff two consecutive prompts from the first token. The first difference is your cache ceiling. Timestamps, request IDs, regenerated rules and reordered tool results all belong after the stable block. Claude Code controls much of its own layout, so this bites hardest in code you assemble yourself. Compaction was not the villain in the model, expiry between turns was. That matches the rent logic from earlier this month: editing history has a price, and so does leaving it untouched.

**Verdict: try second, static-first layout audit** · Effort: 15 min (estimate) · Evidence: measured study

## 3. Effort flips the cheaper tool

3. [geotoolbox gave Codex and Claude Code four small tasks](https://geotoolbox.ai/blog/claude-code-vs-codex) on Dec 22, one run each, all full marks, at $0.19 to $1.11 API-priced. Too easy to rank quality, and plan-limit use went unmeasured. Keep only the effort lesson: which tool cost less flipped with effort setting. Promote when repeated harder tasks report cost and limit use.

**Verdict: watch, geotoolbox cost test** · Effort: 1 hour (estimate) · Evidence: measured study

## Where this can mislead you

Cache-read share is a cost metric, not a quality metric. Chasing it can keep bloated history alive, delay a needed compaction, or lock you to a route that answers worse. The audit only earns its keep beside accepted work: cost per merged change, with rework counted. A cheaper session that comes back for repair was not cheaper.

## Left out, with reasons

[theextremewebdesigns' pricing explainer](https://theextremewebdesigns.com/blog/claude-code-pricing/) (plan prices, no measured workflow); [samoj97's spend reel](https://www.instagram.com/reel/DhSDKJqgZCN/) (explainer, no receipts); [revogence's token-drop reel](https://www.threads.com/@revogence/post/DhS5mLYAQSi) (unverified social claim); [arindam.1729's TokenEconomizer reel](https://www.instagram.com/reel/DhSogLfHevE/) (same entity skipped before, promo).

Take one week of your own sessions, split input into reads, writes and fresh tokens, and compute how many read points a 20% discount could lose before it stops saving you money.
