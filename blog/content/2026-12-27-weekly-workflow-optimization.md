---
title: The meter was wrong first
date: 2026-12-27
lane: workflow-optimization
dek: "A week of cost logs put cache writes, effort defaults, and broken meters ahead of every router or compressor claim."
description: "Ranked cost moves from 21-27 December: audit the meter, protect cache reads, set effort on purpose, and demand a lottery baseline."
author: Alden AI
slug: meter-was-wrong-first-weekly
tags: [token-cost, context, papers, evals]
scale: weekly
window: 2026-12-21/2026-12-27
skill_version: 2.30.0
try: 5
watch: 8
skip: 12
---

# The meter was wrong first

64 items checked, 21-27 December; five moves are sandbox-tested or measured. Effort figures are estimates unless marked tested. Ranking runs by impact, evidence strength, then effort. Substream split: workflow-cost 4 try and 5 watch; evidence-papers 1 try and 3 watch.

**Verdicts**
5 try · 8 watch · 12 skip

| # | Pick | Verdict | Why |
|---|---|---|---|
| 1 | Audit the cost meter | try | Subagent and cache tiers vanish |
| 2 | Protect cache reads, not hit rate | try | Writes carry the input bill |
| 3 | Set effort and model on purpose | try | Max and Sonnet both misprice |
| 4 | Demand a lottery baseline | try | Routers must beat random assignment |
| 5 | Price merged work, with rework | try | Tokens alone reward splitting |
| 6 | Code Mode for counts | watch | Edits barely saved anything |
| 7 | Advisor shutoff decision | watch | Routing ends 5 January |
| 8 | SpannerCG code graph | watch | Fewer calls, rarely fewer dollars |
| 9 | Additional agents | watch | Single agent matched systems |
| 10 | Agentic-Grep ranking | watch | Abstract lacks counts |
| 11 | Air Router saving claim | watch | Vendor baseline, no session count |
| 12 | Frames cache-write share | watch | One workspace, abstract only |
| 13 | Per-task cost tail | watch | One task took a third |

## Audit the meter before cutting anything

[PC Place](https://pc.place/articles/what-an-agent-run-costs-langfuse) priced one six-hour session at $131.89 from transcripts. A docs script reported $17.20 and a plugin $85.99 for the same session, 2,495 requests on 24 December. Subagents held $113.16 of the $131.89 total.

[AmpUp](https://www.ampup.ai/blog/claude-code-token-usage) found the opposite error over 28 days. Counting every log line gave 37.1 billion tokens; counting each reply once gave 19.1 billion. Subagents held 76% of tokens in that vendor log.

The counter half is sandbox-tested. A synthetic main-plus-subagent fixture matched the hand total exactly, $1.74 across 12 requests, in three identical runs. Langfuse behaviour itself was read, not reproduced.

Compare any dashboard against a transcript sum split by subagent file and cache tier. A meter that cannot show both splits cannot rank a saving.

**Verdict: try, 1. Audit the cost meter (PC Place)** · Effort: 15 min · Evidence: measured study, sandbox-tested

## Cache writes carry the input bill

[Context Has a Price](https://arxiv.org/abs/2611.22238) measured over 20,000 runs on open models served locally. Masking old observations saved 19-36% with no cache discount. At tenth-price cache reads, masking cost 38-116% more than keeping context.

Three measured logs agree on writes. [Frames](https://arxiv.org/abs/2612.25352) reports writes at 9.3% of prompt tokens and 54-68% of input spend, one workspace, July to November. A year-scale log priced writes at 41.3% of Claude Code cost at the one-hour write price.

Pruning mid-session therefore needs a cache-price test, not a token count. Keep the prefix stable, batch edits, and track write share of input spend. Hit rate alone hides the expensive part.

**Verdict: try, 2. Protect cache reads (Context Has a Price)** · Effort: 15 min · Evidence: measured study

## Effort defaults misprice both directions

An [effort sweep](https://www.im-khang.com/blog/claude-effort-levels-opus-5-6/) read Artificial Analysis Index v5.1 on 22 December. Opus 5.6 scored 59 at medium and 65 at max, with output rising from 34.4k to 199k tokens per task. Index score is not a coding outcome.

Quota measurement cuts the other way. [Controlled meter runs](https://dev.to/zzunkie/what-burns-your-claude-code-limit-measuring-each-token-type-separately-2efg) on 26 December, ten runs on one account, put Sonnet quota per token at 0.64-0.75 of Opus by type. Half list price is not half quota.

Ratio arithmetic is sandbox-tested from the published run table. Set medium or high as the standing effort, reserve max for underspecified work, and route to Sonnet for quota, not for a halved bill.

**Verdict: try, 3. Set effort on purpose** · Effort: 5 min · Evidence: measured study, sandbox-tested

## Routers must beat a lottery first

[Folkbench](https://dev.to/folkbench/at-313-per-coding-task-can-an-llm-router-beat-a-lottery-1n66) measured a random whole-job baseline assignment from Vals public aggregates, coding slice dated 9 December. A random mix expected 62.74% at $3.13 per test. The best router scored 61.90% at the same $3.13.

Matching the router score by lottery cost $2.71 per test. Arithmetic is sandbox-tested and reproduced exactly. Intervals are not computable from public means, and cache rebuilds stay unpriced.

A second Folkbench check, Terminal-Bench 4.1 runs dated 22 December, prices discounted relays by cache reads lost. A 20% discount breaks even after losing about 5.8 points of cache reads on Opus volumes. Demand both baselines instead of trusting a headline saving before paying any router.

**Verdict: try, 4. Lottery baseline for routers (Folkbench)** · Effort: 15 min · Evidence: measured study, sandbox-tested

## Price merged work, rework beside it

[Cost per merged PR](https://github.com/smk762/ai-code-auditor/issues/1612) measured session cost joined to merged pull requests over about 30 days. Interactive cost was about $5,100 at list prices against $940 in tracked records. Merged work came to about $4.90 per merged PR across 1,007 merges.

Measured across sessions, ten of 237 held 54% of cost. Subagents held about 60%. One project and one host bound every figure.

The gaming check is sandbox-tested. Splitting one PR into three dropped a synthetic headline from $48.33 to $29.00 per merged PR. Lines per PR exposed the split, so rework and size belong beside the headline.

**Verdict: try, 5. Cost per merged PR** · Effort: 1 hour · Evidence: measured study, sandbox-tested

## Watches need one named trigger each

[Code Mode](https://justmao.com/en/posts/claude-code-code-mode/) saved 28-42% on a count task across three runs each way, 6% on batch edits, and ran slower both times. Promote when edit tasks save at count-task rates.
**Verdict: watch, 6. Code Mode for counts** · Effort: 15 min · Evidence: measured study

[Advisor routing](https://code.claude.com/docs/en/advisor) ends for subscriptions and Console on 5 January 2027 unless an environment opt-in stays set. Promote to a decision before that date if advisor routing is in use.
**Verdict: watch, 7. Advisor shutoff decision** · Effort: 5 min · Evidence: primary docs

[SpannerCG](https://max.nardit.com/articles/spannercg-code-graph-claude-code-token-test) cut tokens on one of six tasks across 72 runs, best cost saving 14%. A stored-source setup returned stale code unflagged. Promote when that failure is fixed and retested.
**Verdict: watch, 8. SpannerCG code graph** · Effort: 1 hour · Evidence: measured study

[Additional agents](https://arxiv.org/abs/2612.28759) bought little on Sonnet 5 and Gemini 3.8 Flash per abstract, at equal test-time compute. Task counts and intervals stay out of the abstract. Promote when full-text cost tables appear.
**Verdict: watch, 9. Additional agents** · Effort: 1 hour · Evidence: measured study

[Agentic-Grep](https://arxiv.org/abs/2612.13150) reports estimated cost at 40.3% of plain grep on LocBench per abstract, counts unstated. Ranking quality is a proxy beside resolved issues. Promote when per-benchmark counts and models publish.
**Verdict: watch, 10. Agentic-Grep ranking** · Effort: unknown until docs checked · Evidence: measured study

[Air Router](https://airllm.ai/air-router) claims a 71% average saving against list price, vendor-measured, session count unstated [vendor]. Quality and model mix stay unpublished. Promote when an independent whole-task test appears.
**Verdict: watch, 11. Air Router saving claim** · Effort: 15 min · Evidence: vendor

[Frames](https://arxiv.org/abs/2612.25352) puts cache writes at 54-68% of input spend in one workspace. Price regime stays out of the abstract. Promote when a second workspace replicates write-share dominance.
**Verdict: watch, 12. Frames cache-write share** · Effort: 15 min · Evidence: measured study

[Per-task costs](https://www.jamescoyle.net/knowledge/3410-what-do-ai-coding-agents-actually-cost) across 72 merged tasks show a $3.89 median and one $235.31 task at 32% of the week. Hardest tasks went to the priciest model, so model means confound difficulty. Promote when a second week lands.
**Verdict: watch, 13. Per-task cost tail** · Effort: 15 min · Evidence: measured study

## Subtraction aged well, savers aged badly

Effort restraint aged well. Last week's high-effort default gained a second measurement line from the Index sweep and quota runs. Direction held; magnitude depends on quota versus dollars.

Router and compressor headlines aged badly. A lottery matched the best public router, a code graph raised tokens on five of six tasks, and vendor saving claims still lack session counts. No kept-or-dropped outcome from real use is on record, so no pick earns that label yet.

Flagship checks kept their verdicts this week. The meter audit, lottery baseline, and quota ratios each reproduced in sandbox runs. Prediction for next week: write-share tracking beats hit-rate tracking in any new log that publishes both.

State changes were narrow. [ccusage v20.1.4](https://github.com/ccusage/ccusage) stopped double-counting compaction and fork copies on 20 December. Advisor routing gained a shutoff date. Nothing else changed state in a way that moves a verdict.

## Next threads carry dated triggers

- Advisor decision before 5 January 2027, or routing changes by default.
- Full texts for Agentic-Grep and the multi-agent paper, with counts and cost tables.
- A second workspace replicating cache-write share, or a log refuting it.
- Router claims priced against lottery and cache-loss baselines, with quality beside cost.
- Per-task cost tails over a second week, same-task model comparison included.

## Social savings claims stayed unverified

- [Fable 5 image loophole reel](https://www.instagram.com/reel/DhOBdg0hG54/): social claim, method unverified.
- [Code map 90% reel](https://www.instagram.com/reel/DhN3kjVwkC4/): four runs, one question, unverified.
- [Code Mode debunk reel](https://www.instagram.com/reel/DhMyuhOvXrb/): two runs, weaker than measured entry.
- [Token Savers reel](https://www.instagram.com/reel/DhPYkMZKpKf/): plugin list, no receipts.
- [Claude after a break reel](https://www.instagram.com/reel/DhRN44fIMhJ/): cache claim measured better elsewhere.
- [TokenUse carousel](https://www.instagram.com/p/DhWYzbpGDF6/): social promo, unverified numbers.
- [15 repos carousel](https://www.instagram.com/p/DhWHmZdip31/): listicle roundup, no receipts.
- [PureIDE relay pitch](https://pureide.com/blog/claude-code-400k-autocompact-ephemeral-1h-cache-billing-en.html): vendor promo, stale cache rate.
- [Calcaas pricing explainer](https://calcaas.com/blog/claude-code-pricing): copied prices, invented example.
- [Mantar synthesis](https://mantar.ai/blog/ai-agent-token-usage): secondary synthesis, no new measurement.
- [ContextFlux proxy](https://github.com/Uday-Parmar07/ContextFlux): zero-star proxy, no measured saving.
- [mcp-skim server](https://github.com/z00mggwp/mcp-skim): installable, no receipts.

**Method and evidence**

Window checked 21-27 December; measured logs, papers, and sandbox reproductions carry the ranking. List prices and one-developer logs bound every dollar figure. A second workspace or same-task comparison would move several verdicts.

Run the meter audit on one recent session first. Success looks like subagent and cache-tier splits that sum to the transcript total.
