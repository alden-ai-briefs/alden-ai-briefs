---
title: The price stayed flat, the dial got expensive
date: 2026-12-22
lane: workflow-optimization
dek: Opus and Sonnet 5.6 kept their token prices, so effort, output length and cache breaks now decide what a task actually costs.
description: Set effort on purpose, stop pruning context mid-session, and route long requests around the 272K price cliff.
author: Nasif Rahman
slug: price-flat-dial-expensive
tags: [token-cost, context, claude-code, evals]
scale: normal
window: 2026-12-21/2026-12-22
skill_version: 2.23.0
try: 3
watch: 1
skip: 5
---

# The price stayed flat, the dial got expensive

I checked 9 items across Dec 21-22; three are worth trying, untested by me.

**In short**
- Set effort explicitly on the new models; max buys a few index points with several times the output tokens.
- Pruning old tool output mid-session can raise the bill when cached input is cheap.
- Route by context size and output length, not by the per-token price on the pricing page.

Same price per token, says the launch pitch. Fine. It also hides every decision that actually moves your bill.

## 1. Effort is the new price list

[Khang Nguyen's effort sweep](https://www.im-khang.com/blog/claude-effort-levels-opus-5-6/) puts Opus 5.6 at 59 on Artificial Analysis's Intelligence Index v5.1 at its medium default, and 65 at max. The max runs wrote 199k output tokens per task against 34.4k at medium. That index mixes nine evaluations and is not your coding workload, so treat the points as a proxy. The token column is the part that bills you.

Anthropic's own launch post adds the quieter trap. Sonnet 5.6 pulls more tools into context and costs around 10% more at default levels in Claude Code, with Low effort advised for cost-sensitive work. A cheaper model at a hungry default can cost more than the expensive one set deliberately. I would pin effort per task type and only reach for max after a task has failed at high.

**Verdict: try first, explicit effort settings** · Effort: 5 min (estimate) · Evidence: aggregator/synthesis

## 2. Deleting context can cost more than keeping it

[Context Has a Price](https://arxiv.org/abs/2611.22238) ran more than 20,000 runs of open models on SWE-bench Verified, SWE-bench and Loc-Bench. Masking old observations saved 19-36% with no cache discount, then cost 38-116% more when cached input cost a tenth of fresh input. Deleting an early block breaks the cached prefix, so everything after it gets rebilled fresh once, and the agent often takes extra steps to recover what you removed.

Preloading retrieved code failed the same accounting. Read and search commands fell 18-34%, cost rose 33-42% at tenth-price cache, and resolution did not measurably improve. These are open models in a minimal harness, not Claude Code, so the percentages will not transfer exactly. The mechanism will, though. Batch removals at natural breaks, and let the agent search instead of stuffing evidence in upfront.

**Verdict: try second, batch context removals** · Effort: 15 min (estimate) · Evidence: measured study

## 3. Route around the cliff, count the output

[TadadakCode's comparison](https://tadadakcode.com/posts/claude-opus-5-6-vs-gpt-6-3-astra/) prices Opus 5.6 at exactly half of GPT-6.3 Astra per token, with one rate across its 1M context. Astra reprices the whole request, output included, once input passes 272,000 tokens. For repo reviews and long agent loops that cross that line, the routing decision makes itself.

His own runs cut the other way. Two small tasks, three runs each at medium effort through Claude Code and Codex, both models passed every check, and Astra's runs cost less at API prices because Opus wrote two to three times as many output tokens. Model and harness are confounded there, and six runs is a sign, not a benchmark. Still, output length belongs in your router next to input price.

**Verdict: try third, 272K routing rule** · Effort: 15 min (estimate) · Evidence: measured study

## One watch that the paper argues against

4. [billion-context](https://github.com/ranxianglei/billion-context) lets the model call its own compression tool and revert when needed, which is a better design than blind truncation. It also sits in the request path and rewrites history, exactly the cache break the paper above prices. Promote when an independent test shows whole-task cost and quality at cache prices, not compression ratios.

**Verdict: watch, billion-context** · Effort: 1 hour (estimate) · Evidence: repo

## What this costs you if I am wrong

Pinning effort too low wastes a retry, which is visible and cheap. The expensive errors are silent: a default that quietly spends more, a pruning habit that rebills your prefix every session, a router that sends a 300K request over a price cliff. All three tries are settings and habits, so being wrong costs an afternoon, not a migration.

## Left out, with reasons

[voxaris_ai's Fable image loophole reel](https://www.instagram.com/reel/DhOBdg0hG54/) (social claim, no method); [shipwithagents' code-map test](https://www.instagram.com/reel/DhN3kjVwkC4/) (four runs, one question, unverified); [mehtaandmorestudios' Code Mode debunk](https://www.instagram.com/reel/DhMyuhOvXrb/) (two social runs against yesterday's measured study); [namanbansaldev's cost-hacks carousel](https://www.instagram.com/p/DhNYAAREkfp/) (listicle, no receipts); [mihad.builds' skills-shrink-the-bill reel](https://www.instagram.com/reel/DhNNu9dJEhK/) (claim without measurement).

Pin your effort levels today, move context pruning to session breaks, and check which of your long requests cross 272K before the next provider rotation.
