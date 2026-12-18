---
title: Compact before lunch, not after it
date: 2026-12-18
lane: workflow-optimization
dek: "Gothar's measured transcripts price the post-break turn, and a measured test shrinks the idle MCP tax."
description: "Two cheap checks for a Claude Code bill: when you compact, and whether tool search is actually on."
author: Nasif Rahman
slug: compact-before-lunch-not-after-it
tags: [token-cost, claude-code, context, papers]
scale: normal
window: 2026-12-15/2026-12-18
skill_version: 2.23.0
try: 2
watch: 3
skip: 4
---

Workflow, Cost & Evidence · 18 December 2026

# Compact before lunch, not after it

I checked 9 items across the last few days; two are worth trying, untested by me.

**In short**
- In Gothar's measured transcripts, turns after a break over an hour were a small share of turns and a large share of cost.
- In the same measured transcripts, summarising on return cost more than summarising before the break at moderate context sizes.
- Check tool search is on before deleting MCP servers: idle tax nearly vanished with it in a measured test.

A 269-token answer cost $1.13. The 935-token answer before it cost $0.06. Same session, 86 minutes apart.

## The break is a line item

Compact before you walk away, because the cache will not wait for you. [Gothar](https://gothar.com/en/insights/the-context-tax-2026) (17 Dec 2026) measured and priced 63,065 Claude Code responses from one Mac, 8 October to 16 December, client work excluded, at list prices: $4,835 computed, not compared with an invoice. Turns starting more than an hour after the previous turn were 1.4% of main-session turns and 12.4% of the cost. On Opus 5.5 a cache read is $0.20 per million tokens and a one-hour cache write is $8, so rewriting an expired context costs 40 times reading it. Without a summary in between, the context was rewritten after 319 of 323 such breaks in sessions of at least 50,000 tokens.

The usual remedy is the expensive one. Across 769 measured long breaks on Opus 5.5, a summary made before the break brought the return turn to roughly $0.51 to $0.58 whatever the context size, while summarising after the break cost $0.85 to $1.54 by size band, and more than doing nothing below 200,000 tokens. The groups were not assigned at random and the summary request itself is estimated, since Claude Code does not record it, so treat the gap as direction with a price tag, not a controlled effect. Claude Code can do the early summary itself, by default at 200,000 tokens after about an hour idle; `CLAUDE_CODE_IDLE_COMPACT_MIN_TOKENS` lowers that floor to 100,000. If you pay by API key, your default cache life is five minutes, not an hour, and a coffee break does what lunch does here; `promptCacheTtl` is the setting to check first.

I would lower the idle-compact floor before I bought any token saver. The countercase is real: a summary throws away detail, and Gothar measures none of that quality cost. If your long sessions are long because every detail matters, compacting early trades money for re-reading files later.

**Verdict: try first, 1. Compact before breaks (Gothar context tax)** · Effort: 15 min (estimate) · Evidence: measured study

## Idle MCP servers are cheap, if tool search is on

Check the setting before you delete the servers. A measured [70-run MCP-versus-CLI test](https://hackernoon.com/mcp-vs-cli-for-ai-agents-what-70-claude-code-runs-actually-showed) on Claude Code 2.1.302 found six stub servers with 49 tools added 596 tokens with tool search on, against 7,185 with it off. All 40 interface runs succeeded across five tasks, two interfaces, two models, two runs each; the CLI still won a bulk task on cost, $0.0205 against $0.0263. Stub servers and an easy six-operation tool bound this hard, and one hanging server cost about 30 seconds a session in two runs.

Trimming still matters when tool search is off or a server hangs; with it on, idle tax is close to noise. Run `/context` fresh and compare with the setting toggled. If nothing changes, your servers were never the bill.

**Verdict: try second, 2. Verify tool search before trimming MCP** · Effort: 5 min (estimate) · Evidence: measured study

## Three watches, each missing one receipt

Each watch below is one receipt short of a try.

3. [puq code's harness study](https://arxiv.org/abs/2612.11850) (arXiv, 7 Dec 2026) reports 504 test-graded multi-turn sessions where fixed harness optimisations cut a twelve-turn session's cost 51% on Opus 5.5 and 28% on Sonnet 5.5, and dropping effort from high to medium saved 17-40%. The vendor measured its own agent, and single-turn gains of 40-61% fell to noise across whole sessions. Promote when someone else reproduces the effort effect.
**Verdict: watch, 3. puq code harness optimisations** · Effort: unknown until docs checked · Evidence: vendor-run measured study

4. A [messy-repo pointer test](https://dev.to/joshinamsterdamai/we-made-our-test-repo-messy-with-three-older-notes-that-disagree-claude-code-and-codex-still-4ffo) (17 Dec 2026) ran Claude Code and Codex 60 times over one decision buried in conflicting notes: both picked the latest decision 60 of 60, pointer or not, but Claude Code flagged the conflict 10 of 10 times without a pointer and 1 of 10 with one. One decision, vendor-authored. Promote on a multi-decision replication.
**Verdict: watch, 4. Messy-repo pointer test** · Effort: 15 min (estimate) · Evidence: vendor-run measured study

5. [Polling an idle agent seat](https://arxiv.org/abs/2612.25264) (arXiv, 15 Dec 2026) bills the whole context on every poll, measured on two models the abstract does not name, while a parked blocking-receive process makes no model call at all. That hourly range is arithmetic, not a measured bill. It only binds multi-seat setups; there, block, do not poll.
**Verdict: watch, 5. Blocking receive instead of polling** · Effort: 1 hour (estimate) · Evidence: measured study, preprint

## Skipped, named

[DeepSeek-in-Claude-Code cost arithmetic](https://bunmaska.tech/blog/use-deepseek-with-claude-code-setup-cost-and-catches) (prices checked 17 Dec, example day invented, no task quality measured); [save-token-harness](https://pypi.org/project/save-token-harness/) (vendor trials, four tasks, slice-scoped saving); [Code Mode token claim on Threads](https://www.threads.com/@stefanrows/post/DhDep0oFq_I) (social claim, unverified, one tester, no receipts); [fastsh half-tokens reel](https://www.instagram.com/reel/DhEh-eGyChM/) (social claim, unverified, same entity already checked and rejected).

Start with the free one: lower the idle-compact floor, then look at your first turn back tomorrow. If it still costs ten ordinary turns, the summary is not landing before the cache expires, and that is a settings bug, not a reason to buy a compressor.
