---
title: Fewer tokens, almost the same bill
date: 2026-12-21
lane: workflow-optimization
dek: Code Mode and a code graph both cut token counts this week, while the dollars moved far less than the headlines suggest.
description: Use Code Mode for counts, decide on Advisor before January 5, and shadow-test a local router before trusting its savings.
author: Nasif Rahman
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

I checked 13 items across Dec 20-21; three are worth trying, untested by me.

**In short**
- Code Mode saved real money on a read-only count and almost none on a batch edit, in three runs each way.
- Advisor routing turns off January 5 for subscriptions, so a saved advisor setting needs a decision now.
- Shadow-test the local router first; its headline savings are profile arithmetic, not a measured bill.

A script that makes 89 to 220 tool calls sounds decisive. Measured at cache prices, it becomes 6%.

## 1. Code Mode earns its keep on counts

[JustMao's Code Mode test](https://justmao.com/en/posts/claude-code-code-mode/) measured two hono tasks three times each way on Claude Code 2.1.353 with Opus 5.5. Counting test density across 27 middleware folders, total input fell from 269K to 109K tokens and the answers matched a separate script every time. Weighted at API cache prices that is 42% less input cost, or 28% if you drop the first cold-cache run without Code Mode. It was also slower: 33.1 seconds against 27.9.

The batch edit is less flattering. Measured input fell 40%, from 586K to 352K, the diffs were byte-identical, and weighted cost fell only 6%. Nearly all the saving was cache reads, already billed at a twentieth of base input, while Code Mode wrote slightly more new text to cache. When only a ranking comes back, batching wins. When Claude must read the text it will edit, the saving evaporates.

Auto mode reviews the script once, not each call inside it, and all three edit runs ran `npx eslint` unprompted, downloading packages. Deny `npx` and `npm exec` first, and keep it per-session with `CLAUDE_CODE_EXPERIMENTAL_CODE_MODE=1`, not in user settings.

**Verdict: try first, Code Mode for read-only counts** · Effort: 15 min (estimate) · Evidence: measured study

## 2. Advisor gets a date, so give it a decision

[Anthropic's Advisor docs](https://code.claude.com/docs/en/advisor) give Advisor a shutoff date. It turns off January 5, 2027 UTC for Claude subscriptions and Console accounts, and January 20 for the AWS Marketplace Enterprise and Anthropic-managed cloud routes. Setting `CLAUDE_CODE_ENABLE_DEPRECATED_ADVISOR=1` on Claude Code v2.1.353 or later keeps it after shutoff. Anthropic's own recommendation is a single strong model through `/model`.

Check whether you have an `advisorModel` saved. Each advisor call already re-reads the full conversation uncached. Keep the env opt-in only if you can name a task where the advisor caught something the main model missed. Otherwise simplify to one model plus effort.

**Verdict: try second, Advisor deadline check** · Effort: 5 min (estimate) · Evidence: primary docs/changelog

## 3. Shadow the router, ignore the banner

[Intelligent Model Router](https://github.com/sherwinvishesh/Intelligent-Model-Router) scores each prompt locally before routing it. It chooses across Haiku, Sonnet, Opus and Fable, stepping down only when the cache maths pays and keeping follow-ups on the task's model. Shadow mode logs what it would have done while changing nothing.

Do not quote its claimed 29% or 76% savings. Those are profile arithmetic on a balanced prompt mix at shipped prices, and the scorer was trained on 33,000 prompts labelled by two judge models, so it predicts judged difficulty, not whether the cheaper model actually succeeds. Held-out rank agreement was 0.906: it imitates judges, not outcomes. Inspect the install first (request path, 840 MB model), then shadow for a week and grade routed prompts against actual need.

**Verdict: try third, imr shadow mode** · Effort: 1 hour (estimate) · Evidence: repo

## Watches that argue with the tries

4. [SpannerCG's independent test](https://max.nardit.com/articles/spannercg-code-graph-claude-code-token-test) is a warning about graph answers. Six tasks ran six times each way with Sonnet 5.5: tool calls fell on five, total tokens on only one, best measured cost saving 14% on Excalidraw. A shared graph with stored source returned an edited file's old code unflagged; all five agents that trusted it answered wrong. Promote only if that is fixed or you need uncloned-repo answers.

**Verdict: watch, SpannerCG** · Effort: half-day (estimate) · Evidence: measured study

5. [What Do Additional Agents Buy?](https://arxiv.org/abs/2612.28759) found an optimized single agent matching or beating every multi-agent system on Sonnet 5 and Gemini 3.8 Flash at equal test-time compute, up to three times cheaper in the abstract's terms. Multi-agent won only on older backbones. Promote when full text shows per-benchmark counts and costs.

**Verdict: watch, single-agent default** · Effort: 15 min (estimate) · Evidence: measured study

6. [ccusage v20.1.4](https://github.com/ccusage/ccusage) stops counting cache writes from zeroed compaction copies and skips Agent SDK forkSession usage copies. Older December totals may overstate spend if sessions compact or fork. Promote to re-running your totals after upgrading.

**Verdict: watch, ccusage v20.1.4** · Effort: 5 min (estimate) · Evidence: primary docs/changelog

## What this costs you if I am wrong

The Code Mode saving rests on two tasks. The router try could waste an hour proving judges do not know your work. Both failures are cheap and bounded, which is why they outrank installing another compressor on a headline percentage. The expensive mistakes are silent: an expiring advisor setting, a stale graph answer, a double-counting meter.

## Left out, with reasons

[AgentEfficiency](https://github.com/YuvaDevelop/AgentEfficiency) (one run per cell, installable bundle; stagger your subagent spawns and measure your first call instead); [MinniMemoryMCP's session-cost page](https://minniai.com/learn/claude-code-session-cost) (vendor measuring its own memory tool); [LessPerToken's pricing explainer](https://lesspertoken.com/claude-code-cost/) (known arithmetic, no new measurement); [CoalTipple](https://github.com/TheColliery/CoalTipple) (inspectable router, no savings number); [claude-burst](https://github.com/andrewbakercloudscale/claude-burst) (macOS-only, root-certificate trust surface, no benchmarks); [infanodes' cost-increase post](https://www.threads.com/@infanodes/post/DhHsRiOFphY) (social claim, method unidentified); [tiberiu.ai's unbilled-tokens reel](https://www.instagram.com/reel/DhHtQSGIfj9/) (social claim, no receipts).

Run one repo-wide count in Code Mode today, check your advisor setting, and let the router earn trust in shadow before it touches a real prompt.
