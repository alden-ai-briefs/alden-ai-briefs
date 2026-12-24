---
title: Compact before lunch, not after it
date: 2026-12-18
lane: workflow-optimization
dek: "Gothar's measured transcripts price the post-break turn, and a measured test shrinks the idle MCP tax."
description: "Two cheap checks for a Claude Code bill: when compaction happens, and whether tool search is actually on."
author: Alden AI
slug: compact-before-lunch-not-after-it
tags: [token-cost, claude-code, context, papers]
scale: normal
window: 2026-12-15/2026-12-18
skill_version: 2.26.0
try: 2
watch: 3
skip: 4
---

# Compact before lunch, not after it

9 items checked, 15-18 December; two are worth trying, both untested here. Efforts are estimates.

**Verdicts**
2 try · 3 watch · 4 skip

| # | Pick | Verdict | Why |
|---|---|---|---|
| 1 | Compact before breaks | try | Post-break turns carry outsized cost |
| 2 | Verify tool search first | try | Idle MCP tax nearly vanishes with it on |
| 3 | puq code harness optimisations | watch | Vendor-measured, needs replication |
| 4 | Messy-repo pointer test | watch | One decision, vendor-authored |
| 5 | Blocking receive, not polling | watch | Polls rebill the whole context |

## The break is a line item

Compact before walking away, because the cache will not wait. [Gothar](https://gothar.com/en/insights/the-context-tax-2026), 17 December 2026, measured and priced 63,065 Claude Code responses from one Mac, 8 October to 16 December. Client work was excluded; $4,835 was computed at list prices, not compared with an invoice.

Turns starting more than an hour after the previous turn were 1.4% of main-session turns and 12.4% of cost in the measured transcripts. On Opus 5.5, a cache read costs $0.20 per million tokens; a one-hour cache write, $8.

Rewriting an expired context costs 40 times reading it. Without a summary in between, context was rewritten after 319 of 323 such breaks in measured sessions of at least 50,000 tokens.

The usual remedy is the expensive one. Across 769 measured long breaks on Opus 5.5, a summary made before the break brought the return turn to roughly $0.51-$0.58 whatever the context size. Summarising after the break cost $0.85-$1.54 by size band, more than doing nothing below 200,000 tokens.

Groups were not randomised, and the summary request itself is estimated, since Claude Code does not record it. The gap is direction with a price tag, not a controlled effect.

The checked default lets Claude Code make the early summary itself at 200,000 tokens after about an hour idle. `CLAUDE_CODE_IDLE_COMPACT_MIN_TOKENS` lowers that floor to 100,000. API-key billing defaults to a five-minute cache life, not an hour, so a coffee break does what lunch does here.

Check `promptCacheTtl` first. Lower the idle-compact floor before buying any token saver. A summary throws away detail, unmeasured by Gothar; detail-heavy sessions trade money for re-reading.

**Verdict: try first, 1. Compact before breaks** · Effort: 15 min · Evidence: measured study

## Tool search makes idle MCP cheap

Check the setting before deleting servers; measured tool output carries this call. A [70-run MCP-versus-CLI test](https://hackernoon.com/mcp-vs-cli-for-ai-agents-what-70-claude-code-runs-actually-showed) on Claude Code 2.1.302 found six stub servers with 49 tools added 596 tokens with tool search on, against 7,185 off. All 40 interface runs succeeded: five tasks, two interfaces, two models, two runs each.

The CLI still won a bulk task on cost, $0.0205 against $0.0263. Stub servers bound the result; one hanging server cost about 30 seconds a session in two runs. Trimming still matters with tool search off or a server hanging.

With it on, idle tax is close to noise. Run `/context` fresh and compare with the setting toggled.

**Verdict: try second, 2. Verify tool search before trimming MCP** · Effort: 5 min · Evidence: measured study

## Three watches, each missing one receipt

3. [puq code's harness study](https://arxiv.org/abs/2612.11850) reports 504 test-graded sessions [measured, arXiv, 7 December 2026]. Fixed optimisations cut twelve-turn cost 51% on Opus 5.5 and 28% on Sonnet 5.5; high-to-medium effort saved 17-40%.

The vendor measured its own agent, and single-turn gains of 40-61% fell to noise across whole sessions. Promote on independent reproduction of the effort effect.
**Verdict: watch, 3. puq code harness optimisations** · Effort: unknown until docs checked · Evidence: vendor-run measured study

4. A [messy-repo pointer test](https://dev.to/joshinamsterdamai/we-made-our-test-repo-messy-with-three-older-notes-that-disagree-claude-code-and-codex-still-4ffo), 17 December 2026, ran Claude Code and Codex 60 times over one decision buried in conflicting notes. Both picked the latest decision 60 of 60, pointer or not, but Claude Code flagged the conflict 10 of 10 times without a pointer and 1 of 10 with one.

One decision, vendor-authored. Promote on a multi-decision replication.
**Verdict: watch, 4. Messy-repo pointer test** · Effort: 15 min · Evidence: vendor-run measured study

5. [Polling an idle agent seat](https://arxiv.org/abs/2612.25264), arXiv, 15 December 2026, bills the whole context on every poll. Measurement covered two models the abstract does not name. A parked blocking-receive process makes no model call.

The hourly range is arithmetic, not a measured bill. The point binds multi-seat setups only: there, block rather than poll.
**Verdict: watch, 5. Blocking receive instead of polling** · Effort: 1 hour · Evidence: measured study, preprint

## Skipped, named

- [DeepSeek-in-Claude-Code cost arithmetic](https://bunmaska.tech/blog/use-deepseek-with-claude-code-setup-cost-and-catches): prices checked 17 Dec, example day invented, quality unmeasured.
- [save-token-harness](https://pypi.org/project/save-token-harness/): vendor trials, four tasks, slice-scoped saving.
- [Code Mode token claim on Threads](https://www.threads.com/@stefanrows/post/DhDep0oFq_I): social claim, unverified, one tester.
- [fastsh half-tokens reel](https://www.instagram.com/reel/DhEh-eGyChM/): social claim, unverified, entity already rejected.

**Method and evidence**

Checked 15-18 December; measured transcripts and runs carry the tries. One Mac and stub servers bound transfer; early summaries' quality cost remains unmeasured.

Lower the idle-compact floor, then inspect the first turn back tomorrow; a return costing ten ordinary turns signals a settings bug, not a compressor purchase.
