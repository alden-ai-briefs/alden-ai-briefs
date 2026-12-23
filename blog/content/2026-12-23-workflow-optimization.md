---
title: Your token total counted replies twice
date: 2026-12-23
lane: workflow-optimization
dek: Two log audits found the same leak from opposite ends: inflated totals, and subagents quietly taking most of the spend.
description: Count replies once before trusting a token total, then join cost to merged work and rework.
author: Nasif Rahman
slug: token-total-counted-replies-twice
tags: [token-cost, context, evals, claude-code]
scale: normal
window: 2026-12-22/2026-12-23
skill_version: 2.23.0
try: 2
watch: 2
skip: 5
---

# Your token total counted replies twice

I checked 9 items across Dec 22-23; two are worth trying, untested by me.

**In short**
- Count each reply once. Summing log lines can nearly double a token total.
- Join session cost to merged work, with rework beside it, or the number rewards churn.
- Subagents took most of the spend in both audits. Audit their model and effort first.

Before a token total says anything about work, it says something about counting rules. Two people checked theirs this week, and both found money hiding in the join.

## 1. Count each reply once, then look at subagents

[AmpUp counted one co-founder's Claude Code logs two ways](https://www.ampup.ai/blog/claude-code-token-usage). Summing every log line gave 37.1 billion tokens over 28 full days. Counting each reply once gave 19.1 billion. Thinking, text and tool-call lines can each repeat the whole reply's usage, so a line sum bills the same reply again. The author says Anthropic fixed the Stats display on Dec 21 in version 2.1.354, with no sign billing changed. Check your version before quoting any December total.

The corrected split is the useful part. In [the companion analysis](https://www.ampup.ai/blog/claude-code-wrapped), rereading was 97.5% of tokens and 52% of list-price cost, cache saving 2.2% of tokens and 31% of cost, and output 0.3% of tokens and 17% of cost. Subagents took 76% of tokens. That is one heavy user who keeps long sessions, measured by a vendor selling memory, and the year figure is an estimate from recent weeks. I would still copy the audit, not the percentages. Count your logs once per reply, split main from subagent, and price each slice.

**Verdict: try first, reply-count audit** · Effort: 15 min (estimate) · Evidence: measured study

## 2. Price the merged PR, keep rework in frame

[smk762 joined interactive Claude sessions to pull requests](https://github.com/smk762/ai-code-auditor/issues/1612) over about 30 days, measured from local transcripts. Interactive sessions came to about $5,100 at list prices, over five times the $940 in their spend record. Sessions that created a PR held 97% of that interactive cost, across 1,039 PRs with 1,007 merged, roughly $4.90 per merged PR. Cache writes were 40% of cost, cache reads 34%, output 26%. Subagents were about 60% of cost, and 10 of 237 sessions took 54%.

I'd steal the metric design before the dollar figure. Cost per merged PR sits beside rework ratio and PR size, because PR counts and lines are easy to inflate. Estimates at list prices never get added to billed spend, and uncovered tools show as not covered, never zero. One host, one project, and the rework join is not built yet. Still, this is the denominator your provider rotation needs. Cheaper per token means little if the sessions that merge also come back for repair.

**Verdict: try second, cost per merged PR** · Effort: 1 hour (estimate) · Evidence: measured study

## Two watches, one old paper and one vendor claim

3. [Agentic-Grep](https://arxiv.org/abs/2612.13150) is a Dec 8 catch-up, not a new release. It ranks grep matches using trajectory context and accounts for code already shown, instead of dumping unranked matches into context. The abstract reports, measured on its benchmarks, estimated LocBench cost at 40.3% of plain grep with 42.2% fewer model calls, and the most SWE-bench Verified issues resolved with 10% fewer tokens. Counts, models and intervals are not in the abstract, so promote only after the full text shows them.

**Verdict: watch, Agentic-Grep** · Effort: 1 hour (estimate) · Evidence: measured study

4. [Air Router](https://airllm.ai/air-router) routes each agent step to a cheaper tier while trying to keep warm caches, which is the right mechanism. Its 71% average saving is [unverified] vendor arithmetic: saved dollars over list-price dollars in its own sessions, with no session count or quality check published. The page also says 0% fee in one place and 5% on BYOK savings in another. Promote when an independent test reports whole-task cost and quality, and the fee scope is clear.

**Verdict: watch, Air Router** · Effort: 1 hour (estimate) · Evidence: vendor

## What this costs you if I am wrong

A reply-count audit costs an afternoon and can only make your totals smaller and truer. The riskier move is acting on the subagent share before measuring your own. Cutting subagents that carry real exploration trades visible spend for invisible retries. Measure first, then set model and effort per subagent type, then measure again on merged work.

## Left out, with reasons

[norepeat](https://github.com/zhoskicoder/norepeat) (installable plugin, belongs with extensions); [RoutineCode's tool comparison](https://routinecode.routinecrew.net/blog/claude-code-token-saving-tools-compared) (vendor comparing tracked tools, tests of 2-5 runs); [heystevetan's TokenEconomizer reel](https://www.instagram.com/reel/DhP0KjKzrfM/) (same entity skipped Dec 20); [pepegrows' cache-break reel](https://www.instagram.com/reel/DhRN44fIMhJ/) (already measured better on Dec 18); [bavlin_ai's Token Savers reel](https://www.instagram.com/reel/DhPYkMZKpKf/) (plugin listicle, no receipts).

Update Claude Code, count one month of logs by reply, and split subagent cost before your next routing change.
