---
title: Max effort bought almost nothing
date: 2026-12-20
lane: workflow-optimization
dek: LatentBench ran four models at high and max on one app; Fora Soft counted 18 days of logs in dollars, not tokens.
description: Default to high effort, count cost per accepted feature, and watch symbol-indexed navigation.
author: Nasif Rahman
slug: max-effort-bought-almost-nothing
tags: [token-cost, context, papers, evals]
scale: normal
window: 2026-12-19/2026-12-20
skill_version: 2.23.0
try: 2
watch: 1
skip: 5
---

# Max effort bought almost nothing

I checked 8 items across Dec 19-20; two are worth trying, untested by me.

**In short**
- Three of four models scored the same at max as at high, for 1.7 to 5.5 times the estimated cost.
- Cache reads dominate token counts while output and cache writes carry a far larger share of dollars.
- Set effort deliberately per task, and judge spend by accepted work rather than tokens burned.

Fable 5.2 at max took 105 minutes and an estimated $39.00 to earn the same 25 of 27 checks it earned at high for $7.13. That pair alone would be easy to dismiss. It was not an outlier.

## 1. LatentBench makes max the exception

[LatentBench](https://latent.tokyo/en/articles/2026-12-20-latentbench-codex-claude-effort-cost) built one customer app eight ways, Dec 19-20. Sol 6.2 and Astra 6.3 ran in Codex, Opus 5.5 and Fable 5.2 in Claude Code, each once at high and once at max. All eight builds passed all 10 functional checks and all 8 data-design checks. Sol stayed at 24 of 27 while cost rose from $0.44 to $1.37, Astra stayed at 24 from $1.89 to $3.23, and Fable stayed at 25. Only Opus moved, 24 to 26, from $2.43 to $10.07.

Those two Opus points were login throttling and CSV formula protection, both deliberately withheld from the brief. So max did not buy better execution of specified work here. It bought unprompted paranoia. That is worth paying for on auth, exports, and anything touching other people's data. It is a poor default for a feature you have already specified and will test.

The caveats still matter: one run per cell, one task, costs estimated at API rates while running on subscriptions, and Astra graded the apps with its own error rate unreported. One run is discovery, not reliability. Still, the direction matches what this brief keeps finding about effort as the cheapest routing lever you already own.

I would leave high as the working default and name the reason before switching any session to max. If the reason is just "this feels important", that is the $31.87 Fable lesson talking.

**Verdict: try first, LatentBench effort default** · Effort: 5 min (estimate) · Evidence: measured study, one run per cell

## 2. Fora Soft counts dollars, then accepted features

[Fora Soft](https://www.forasoft.com/blog/article/ai-software-development-cost) measured and recomputed 18 days of team agent logs, Dec 1-18, at list prices. In Opus 5.5, cache reads were 97.3% of tokens but 43-50% of cost, the range coming from unknown cache-write lifetime. Output was 0.4% of tokens and 17-20% of cost. A token counter would tell you to attack the reads. The dollars say writes and output matter far more than their token share suggests.

The second number is the one to steal. In their measured count from one internal project, 95 of 205 tasks that reached review or testing came back at least once, a 53.7% first-pass rate. Every return repeats tokens and human review together. Their cost-per-accepted-feature model then assumes $100 an hour, 20 minutes of review, and $5 of tokens per attempt, so its roughly 10% token share is an assumption-driven model, not a measurement. They also sell cost audits. Discount accordingly, then keep the accounting shape.

For a solo setup the translation is simple: track returns, not just usage. If a cheaper model or lower effort doubles your rework, the token saving is fictional. Count what a finished, accepted change cost you in money and attention, failed attempts included.

**Verdict: try second, Fora Soft cost accounting** · Effort: 1 hour (estimate) · Evidence: measured vendor logs

## 3. SWELSP annotates the search you already run

[SWELSP](https://arxiv.org/abs/2612.29124) annotates bash search output with Language Server Protocol symbol identifiers agents can follow to definitions and references. Its measured abstract results put API cost down 10.1-21.3% on SWE-bench Multilingual and 19.8-29.6% on SWE-QA, performance maintained. Sample sizes and models are absent from the abstract, and no Claude Code path exists yet. Promote when full text and code check out.

**Verdict: watch, SWELSP** · Effort: unknown until docs checked · Evidence: measured study, preprint abstract

## The bill is effort plus rework

Neither try asks you to install anything, which is why both outrank the plugin-shaped options today. The risk is over-reading small samples: one LatentBench task and one agency's logs. Treat both as defaults to test against your own sessions for a week, not as laws. If max keeps catching security issues your briefs miss, that is data too, and it would change my ranking.

## Left out, with reasons

[TokenEconomizer](https://github.com/microsoft/TokenEconomizer) (strong October paper, installable plugin, not December news); [Hadrian Lim's Pi transcript comparison](https://hadrianlim.com/blog/harness-development-with-pi/) (different calendar windows per harness, no controlled comparison); [harnesstax secondary report](https://techpicks.dev/en/news/43cdcf88-1423-81ba-93f2-fc80cb688703) (repeated-input finding already covered from primaries); [PureIDE compaction math](https://pureide.com/blog/claude-code-400k-auto-compaction-cache-math-en.html) (calculator model, no measured sessions); [codewith_ari's startup-token carousel](https://www.instagram.com/p/DhITii0Jk6z/) (social claim, no receipts).

Start tomorrow at high, write down every max switch and what it caught, and count returns before you count tokens.
