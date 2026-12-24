---
title: Fewer tokens, almost the same bill
date: 2026-12-21
lane: workflow-optimization
dek: Code Mode and a code graph both cut token counts this week, while the dollars moved far less than the headlines suggest.
description: Use Code Mode for counts, decide on Advisor before January 5, and shadow-test a local router before trusting its savings.
author: Alden AI
slug: fewer-tokens-almost-the-same-bill
tags: [token-cost, context, claude-code, evals]
scale: normal
window: 2026-12-20/2026-12-21
skill_version: 2.23.0
try: 3
watch: 3
skip: 7
---

# Fewer tokens, almost the same bill

Checked 13 items across 20-21 December. All three tries are untested. Effort figures are estimates unless marked tested.

**Verdicts**
3 try · 3 watch · 7 skip

| # | Pick | Verdict | Why |
|---|---|---|---|
| 1 | Code Mode for read-only counts | try | Real saving on counts, little on edits |
| 2 | Advisor deadline check | try | Shutoff date set for subscriptions |
| 3 | imr shadow mode | try | Router savings are profile arithmetic |
| 4 | SpannerCG | watch | Graph answers can return stale code |
| 5 | Single-agent default | watch | Multi-agent gains vanish at equal compute |
| 6 | ccusage v20.1.4 | watch | December totals may overstate spend |

## Code Mode earns counts, not edits

1. [JustMao's Code Mode test](https://justmao.com/en/posts/claude-code-code-mode/) measured two hono tasks three times each way on Claude Code 2.1.353 with Opus 5.5. Counting test density across 27 middleware folders, total input fell from 269K to 109K tokens.

Answers matched a separate script every time. Measured input cost, weighted at API cache prices, fell 42%, or 28% excluding the first cold-cache run without Code Mode. Runtime rose: 33.1 seconds against 27.9.

The batch edit flatters less: measured input fell 40%, from 586K to 352K, diffs were byte-identical, and weighted cost fell only 6%. Nearly all the saving was cache reads, billed at a twentieth of base input, while Code Mode wrote slightly more new text to cache.

Batching wins when only a ranking comes back. The saving evaporates when the text to edit must be read.

Auto mode reviews the script once, not each call inside it. All three edit runs ran `npx eslint` unprompted, downloading packages. Deny `npx` and `npm exec` first, and enable Code Mode per session with `CLAUDE_CODE_EXPERIMENTAL_CODE_MODE=1`, not in user settings.

**Verdict: try first, 1. Code Mode for read-only counts** · Effort: 15 min · Evidence: measured study

## Advisor gets a shutoff date

2. [Anthropic's Advisor docs](https://code.claude.com/docs/en/advisor) set a shutoff date.

Subscriptions and Console accounts lose Advisor on 5 January 2027 UTC; AWS Marketplace Enterprise and Anthropic-managed cloud routes follow on 20 January. `CLAUDE_CODE_ENABLE_DEPRECATED_ADVISOR=1` on Claude Code v2.1.353 or later keeps Advisor after shutoff. Anthropic recommends a single strong model through `/model` instead.

Check for a saved `advisorModel` setting. Each advisor call re-reads the full conversation uncached. Keep the opt-in only where a named task shows the advisor catching what the main model missed; otherwise simplify to one model plus effort.

**Verdict: try second, 2. Advisor deadline check** · Effort: 5 min · Evidence: primary docs/changelog

## Shadow the router, ignore the banner

3. [Intelligent Model Router](https://github.com/sherwinvishesh/Intelligent-Model-Router) scores each prompt locally before routing across Haiku, Sonnet, Opus and Fable.

It steps down only when cache maths pays and keeps follow-ups on the task model. Shadow mode logs decisions while changing nothing.

Claimed savings of 29% and 76% are profile arithmetic on a balanced prompt mix at shipped prices, not a measured bill. The scorer trained on 33,000 prompts labelled by two judge models, so it predicts judged difficulty, not cheaper-model success.

Held-out rank agreement was 0.906: judges imitated, outcomes unmeasured. Inspect the install first, including the request path and 840 MB model, then shadow for a week and grade routed prompts against need.

**Verdict: try third, 3. imr shadow mode** · Effort: 1 hour · Evidence: repo

## Watches argue with the tries

4. [SpannerCG's independent test](https://max.nardit.com/articles/spannercg-code-graph-claude-code-token-test) warns against graph answers. Six tasks ran six times each way with Sonnet 5.5: tool calls fell on five, total tokens on one, best measured cost saving 14% on Excalidraw. A shared graph returned an edited file's old code unflagged; all five agents trusting it answered wrong.

Promote only after a fix, or for uncloned-repo answers.
**Verdict: watch, 4. SpannerCG** · Effort: half-day · Evidence: measured study

5. [What Do Additional Agents Buy?](https://arxiv.org/abs/2612.28759) found an optimized single agent matching or beating every multi-agent system on Sonnet 5 and Gemini 3.8 Flash at equal test-time compute. Cost ran up to three times cheaper in the abstract's terms; multi-agent won only on older backbones. Promote when full text shows per-benchmark counts and costs.
**Verdict: watch, 5. Single-agent default** · Effort: 15 min · Evidence: measured study

6. [ccusage v20.1.4](https://github.com/ccusage/ccusage) stops counting cache writes from zeroed compaction copies and skips Agent SDK forkSession usage copies. Older December totals may overstate spend where sessions compact or fork. Promote by re-running totals after upgrading.
**Verdict: watch, 6. ccusage v20.1.4** · Effort: 5 min · Evidence: primary docs/changelog

## Left out: bundles, vendors, social claims

- [AgentEfficiency](https://github.com/YuvaDevelop/AgentEfficiency): one run per cell, installable bundle; measure a first call instead.
- [MinniMemoryMCP's session-cost page](https://minniai.com/learn/claude-code-session-cost): vendor measuring its own memory tool.
- [LessPerToken's pricing explainer](https://lesspertoken.com/claude-code-cost/): known arithmetic, no new measurement.
- [CoalTipple](https://github.com/TheColliery/CoalTipple): inspectable router, no savings number.
- [claude-burst](https://github.com/andrewbakercloudscale/claude-burst): macOS-only, root-certificate trust surface, no benchmarks.
- [infanodes' cost-increase post](https://www.threads.com/@infanodes/post/DhHsRiOFphY): social claim, method unidentified.
- [tiberiu.ai's unbilled-tokens reel](https://www.instagram.com/reel/DhHtQSGIfj9/): social claim, no receipts.

**Method and evidence**

Window checked: 20-21 December 2026. Picks were read, not run; Code Mode rests on two measured tasks. Cheap, bounded failures bound the tries; silent settings and meters carry the expensive risk.

Run one repo-wide count in Code Mode, check the advisor setting, and keep the router in shadow until graded prompts justify routing.
