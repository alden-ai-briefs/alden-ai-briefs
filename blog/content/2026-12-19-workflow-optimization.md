---
title: Sweep context late, audit the meter first
date: 2026-12-19
lane: workflow-optimization
dek: "LazySweep prices when to edit old tool results, and one usage tool reported reasoning tokens as zero."
description: "Two checks before buying a token saver: batch your context edits, and verify your cost meter reads thinking tokens."
author: Nasif Rahman
slug: sweep-context-late-audit-the-meter
tags: [token-cost, context, papers, claude-code]
scale: normal
window: 2026-12-17/2026-12-19
skill_version: 2.23.0
try: 2
watch: 1
skip: 4
---

Workflow, Cost & Evidence · 19 December 2026

# Sweep context late, audit the meter first

I checked 7 items from the last three days; two are worth trying, untested by me.

**In short**
- Editing old tool results out of context breaks the cached prefix, so eager cleanup can cost more input than it saves.
- One measured usage tool never read thinking tokens, so its reasoning total sat at zero while the logs said otherwise.
- Batch context edits, then check your meter against raw logs before trusting any saving it reports.

Your cost dashboard may be lying by omission. That is the cheaper problem to fix, and it comes second below only because the paper explains why the first habit exists at all.

## Mark it dead, sweep it later

Stop masking old tool results the moment they look stale. [LazySweep](https://arxiv.org/abs/2612.28038) (arXiv, 17 Dec 2026) treats a dead token as rent: it costs a cache read on every call until you sweep it, and sweeping pays to recompute everything retained after the edit. Sweep when the rent paid reaches that recompute price, not on a fixed schedule. Measured across 7,215 sessions and seven price ratios, that rule stayed within 6.8% of the exact optimum computed in hindsight; a fixed schedule tuned to each ratio was up to 13.5% off. In five preregistered live runs on SWE-bench Verified, LazySweep solved within 2 points of eager masking while eager masking paid 1.6 to 2.3 times as much for input.

This is an abstract, not a tool you can install today, and the abstract does not name the models or where the sessions came from. The habit still transfers to a harness you control: mark dead results, batch the removal, and let one sweep break the prefix once instead of paying that break on every tidy-up. I would change the trigger before I changed the mask. The countercase is a context window about to overflow, where waiting is not thrift, it is a forced compaction at the worst moment.

**Verdict: try first, 1. Batch context sweeps (LazySweep)** · Effort: 1 hour (estimate) · Evidence: measured study, preprint

## Reasoning tokens, reported as zero

Check the meter before you optimise against it. A [usage-tool issue](https://github.com/hacker1db/ai-usage/issues/32) (18 Dec 2026), measured against an independent reader of the same raw logs over 30 days, found the tool never read `thinking_tokens`, so Claude Code reasoning was reported as 0. The same audit found the first duplicate message id winning over the final one, Codex model fields ignored, guardian responses uncounted, and about 20% of Codex cost unpriced because newer models were missing from its price table. Long-context price tiers were missing too.

That is one small tool, and it proves nothing about the meter you run. It does give you the audit in one sitting: pick a session, read the raw log, and compare thinking tokens, duplicate ids, model names, and the price tier your prompt size actually falls in. If those four agree, your dashboard earned its numbers. If they do not, every saving you measured this month is a saving against a broken baseline, which is worse than no baseline because it looks precise.

**Verdict: try second, 2. Audit your usage meter against raw logs** · Effort: 15 min (estimate) · Evidence: repo issue, self-measured

3. [Glean's glean-auto routing](https://aiincontext.com/articles/glean-routes-claude-code-and-codex-sessions-to-cut-model-spending) (18 Dec 2026) pins model and effort per session; secondary reports of its own evaluation claim savings from 4% to 61% by baseline replaced, unverified. No primary table found, enterprise-only. Effort is a routing input, not a personality trait. Promote on the primary table or independent replication.

**Verdict: watch, 3. Glean session routing** · Effort: commitment · Evidence: aggregator report of vendor evaluation, unverified

## Left out, by name

[Delete-your-prompt-rules repo audit](https://feedsmonitor.com/article/claude-code-anthropic-says-delete-your-prompt-rules-here-s-where-we-43655de4e0) (derivative of Anthropic's unhobbling post, already checked here; five-repo audit, no new measurement); [Ponytail plugin listicle reel](https://www.instagram.com/reel/DhHNSWstC2O/) (social claim, unverified, no receipts); [snapshot-command context reel](https://www.threads.com/@simonkapell/post/DhFhVBaiN3e) (social claim, unverified, one user); [Claude foreman, local worker reel](https://www.threads.com/@infanodes/post/DhHaa5xmx7s) (social claim, unverified, one task, output tokens only).

Start with the meter. Fifteen minutes against raw logs tells you whether the numbers you would use to judge a context sweep mean anything at all.
