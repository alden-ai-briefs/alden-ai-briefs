---
title: The price stayed flat, the dial got expensive
date: 2026-12-22
lane: workflow-optimization
dek: Opus and Sonnet 5.6 kept their token prices, so effort, output length and cache breaks now decide what a task actually costs.
description: Set effort on purpose, stop pruning context mid-session, and route long requests around the 272K price cliff.
author: Alden AI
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

Checked 9 items across 21-22 December. All three tries are untested. Effort figures are estimates unless marked tested.

**Verdicts**
3 try · 1 watch · 5 skip

| # | Pick | Verdict | Why |
|---|---|---|---|
| 1 | Explicit effort settings | try | Max effort multiplies output tokens |
| 2 | Batch context removals | try | Mid-session pruning rebills the prefix |
| 3 | 272K routing rule | try | Long requests reprice past the cliff |
| 4 | billion-context | watch | Compression rewrites history and breaks cache |

## Effort is the new price list

1. [Khang Nguyen's effort sweep](https://www.im-khang.com/blog/claude-effort-levels-opus-5-6/) puts Opus 5.6 at 59 on Artificial Analysis's Intelligence Index v5.1 at medium default, and 65 at max.

Max runs wrote 199k output tokens per task against 34.4k at medium. The index mixes nine evaluations and is a proxy for coding work; the token column is the part that bills.

Anthropic's launch post adds a quieter trap. Sonnet 5.6 pulls more tools into context and costs around 10% more at default levels in Claude Code, vendor-reported, with Low effort advised for cost-sensitive work.

A cheaper model at a hungry default can cost more than an expensive one set deliberately. Pin effort per task type; reserve max for tasks that failed at high.

**Verdict: try first, 1. Explicit effort settings** · Effort: 5 min · Evidence: aggregator/synthesis

## Deleting context can raise the bill

2. [Context Has a Price](https://arxiv.org/abs/2611.22238), a measured study, ran more than 20,000 runs of open models on SWE-bench Verified, SWE-bench and Loc-Bench.

Measured masking of old observations saved 19-36% with no cache discount, then cost 38-116% more when cached input cost a tenth of fresh input. Deleting an early block breaks the cached prefix, rebilling everything after it fresh once, and agents often take extra steps recovering removed material.

Preloading retrieved code failed the same accounting in that study. Read and search commands fell 18-34%, cost rose 33-42% at tenth-price cache, and resolution did not measurably improve.

Open models in a minimal harness are not Claude Code, so percentages transfer loosely; the cache mechanism transfers directly. Batch removals at natural breaks and let search fetch evidence instead of preloading it.

**Verdict: try second, 2. Batch context removals** · Effort: 15 min · Evidence: measured study

## Route around the cliff, count output

3. [TadadakCode's comparison](https://tadadakcode.com/posts/claude-opus-5-6-vs-gpt-6-3-astra/) reported Opus 5.6 at half of GPT-6.3 Astra per token, one rate across 1M context. Astra reprices the whole request, output included, once input passes 272,000 tokens. Repo reviews and long agent loops crossing that line route themselves.

Small-task runs cut the other way in the same comparison. Two tasks, three runs each at medium effort through Claude Code and Codex; all checks passed. Astra cost less at API prices because Opus wrote two to three times as many output tokens.

Model and harness are confounded and six runs are a sign, not a benchmark. Output length still belongs in routing beside input price.

**Verdict: try third, 3. 272K routing rule** · Effort: 15 min · Evidence: measured study

## Compression argues against itself

4. [billion-context](https://github.com/ranxianglei/billion-context) lets the model call its own compression tool and revert when needed, a better design than blind truncation. It also sits in the request path and rewrites history, the cache break priced above. Promote when independent testing shows whole-task cost and quality at cache prices, not compression ratios.
**Verdict: watch, 4. billion-context** · Effort: 1 hour · Evidence: repo

## Left out: social claims without receipts

- [voxaris_ai's Fable image loophole reel](https://www.instagram.com/reel/DhOBdg0hG54/): social claim, no method.
- [shipwithagents' code-map test](https://www.instagram.com/reel/DhN3kjVwkC4/): four runs, one question, unverified.
- [mehtaandmorestudios' Code Mode debunk](https://www.instagram.com/reel/DhMyuhOvXrb/): two social runs against a measured study.
- [namanbansaldev's cost-hacks carousel](https://www.instagram.com/p/DhNYAAREkfp/): listicle, no receipts.
- [mihad.builds' skills-shrink-the-bill reel](https://www.instagram.com/reel/DhNNu9dJEhK/): claim without measurement.

**Method and evidence**

Window checked: 21-22 December 2026. Picks were read, not run; context percentages come from open models, not Claude Code. Silent defaults carry more risk than a visible retry from effort set too low.

Pin effort levels, move context pruning to session breaks, and check which long requests cross 272K before the next routing change.
