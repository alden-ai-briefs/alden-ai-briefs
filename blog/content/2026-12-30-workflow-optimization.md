---
title: Load tools early, or pay for history again
date: 2026-12-30
lane: workflow-optimization
dek: "Tool search cheapened five of eight chats and still raised the total, because late tool loads rewrite the cached history."
description: "Check cache writes on the longest session, price closed sessions with subagents split, and cut messages that need no reply."
author: Alden AI
slug: load-tools-early-cache-history
tags: [token-cost, context, claude-code]
scale: normal
window: 2026-12-29/2026-12-30
skill_version: 2.30.0
try: 2
watch: 2
skip: 4
---

# Load tools early, or pay for history again

8 items checked; both tries are sandbox-tested. Effort figures are estimates unless marked tested.

**Verdicts**
2 try · 2 watch · 4 skip

| # | Pick | Verdict | Why |
|---|---|---|---|
| 1 | Load tools early or defer them | try | Late loads rewrite cached history |
| 2 | tokenmeter session price | try | Closed sessions, subagents split out |
| 3 | TokenPilot eviction paper | watch | Big cuts, baselines unnamed in abstract |
| 4 | Fleet re-read audit | watch | Most tokens not human-started |

## One long chat erased five savings

Try the [load-early check](https://www.hinzel.ai/blog/tool-search-prompt-cache/) before shrinking a tool list. In the measured test, eight stored chats ran twice each on Claude Sonnet 5.5, once with 134 tools up front and once with 16 plus search. Five chats got cheaper, both ways passed 14 of 16 runs, and the total still rose 71%.

Sandbox recomputation of the measured table gives +70.5% overall and 1.0% cheaper without the long chat. That long chat ran about 56 turns, loaded tools seven or eight times, and cost 133% more with search. It wrote 688,000 cache tokens against 131,000 with all tools up front.

Order does the damage. Tools sit before the system prompt and messages, so adding one tool late rewrites everything after it. At the tested prices a cache write costs 1.25 times a normal token and a read 0.05, so rewritten history costs 25 times a read.

Mark rarely used tools `defer_loading` where the provider supports it, so descriptions land inside the conversation instead. Otherwise load tool groups early, in one change, and keep the list order stable. Success is flat cache-write counts on the longest session, not a smaller first prompt.

Price the check at your own read rate first. At a 0.1 read rate the same measured test gave +29%, and on a model with no write premium the total fell 11%.

**Verdict: try first, 1. Load tools early or defer them** · Effort: 15 min · Evidence: measured study

## Price the session after it closes

Try [tokenmeter](https://github.com/dean0x/tokenmeter) 0.19.0 instead of guessing at sessions `/usage` cannot answer for, checked 30 December. It reads Claude Code and Codex logs on disk, prices the main session, compacts, and subagents on separate rows, and needs no proxy or key. The [release post](https://dean0x.github.io/posts/what-did-this-claude-code-session-cost/) is dated 29 December.

The accuracy check is the author's, and it errs low: against the total Claude Code keeps itself, across copies of 120 real sessions, tokenmeter never came out above it. The vendor total ran about 4% higher typically and 68% higher on a web-research-heavy session, because web tokens are absent from logs. Codex token totals matched exactly in 192 of 193 threads.

Sandbox testing covered install and the empty state only: an isolated install ran, and `tokenmeter cost` with no session logs exited with a clean no-session message. No real log was priced in the sandbox, so the accuracy figures rest on the author comparison.

Install with `npm install --global @dean0x/tokenmeter@0.19.0`, then run `tokenmeter cost` in the folder where a session started. Read the subagent row against the main row first; separately launched agents need their own run. List price is not a bill, and old sessions get current prices.

**Verdict: try, 2. tokenmeter session price** · Effort: 5 min · Evidence: measured study

## Papers and fleets need a second look

3. [TokenPilot](https://arxiv.org/abs/2606.17016) claims 56-87% cost cuts from prefix-stable context eviction on two benchmarks, abstract only, baselines unnamed there [unverified]. Promote when full-text baselines and task scores are read.
**Verdict: watch, 3. TokenPilot eviction paper** · Effort: 1 hour · Evidence: primary

4. [Fleet re-read audit](https://www.irismed.co/blog-post/agent-tokens-are-mostly-re-reading): 95.8% of tokens were re-reads over 30 days, 17% human-started, startup near 59,000 of 121,000 tokens per coordinator turn. Promote when post-change savings are measured, not replayed.
**Verdict: watch, 4. Fleet re-read audit** · Effort: 15 min · Evidence: measured study

## Screenshots and forks stay unverified

- [agburn](https://github.com/edudar-dev/agburn): zero-star spend CLI, no accuracy receipts.
- [9router fork](https://github.com/MythEclipse/9router): zero-star gateway fork, provider claim unverified.
- [Context Model post](https://www.threads.com/@callmehouck/post/DhiBvL9G7A_): dashboard screenshot, no primary.
- [TokenEconomizer reel](https://www.instagram.com/reel/DhjbG34Aj8E/): already-skipped plugin, social claim.

**Method and evidence**

Window 29 to 30 December; Hinzel totals sandbox-recomputed, tokenmeter sandbox-installed and run empty. Eight chats, one price pair, and author-run accuracy checks bound both tries.

Check cache writes on the longest session today. Success is a late tool load that no longer rewrites the history behind it.
