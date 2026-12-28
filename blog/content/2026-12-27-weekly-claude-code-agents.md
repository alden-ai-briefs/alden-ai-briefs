---
title: Defaults moved, gates held
date: 2026-12-27
lane: claude-code-agents
dek: "Claude and Codex changed defaults under existing installs, while new harnesses split on permissions, identity and who decides done."
description: "The week ranked: check the 5.6 effort reset, script Codex effort, run one code gate, and keep ten harnesses and models on watch."
author: Alden AI
slug: defaults-moved-gates-held
tags: [agents, claude-code, codex, models, orchestration]
scale: weekly
window: 2026-12-21/2026-12-27
skill_version: 2.30.0
try: 4
watch: 10
skip: 10
---

# Defaults moved, gates held

63 items checked across seven daily briefs, 21-27 December; one try is sandbox-tested. Effort figures are estimates unless marked tested. Ranking runs by impact on an existing setup, then evidence, then effort.

**Verdicts**
4 try · 10 watch · 10 skip

| # | Pick | Verdict | Why |
|---|---|---|---|
| 1 | Claude Opus 5.6 and Sonnet 5.6 | try | New defaults, effort reset to check |
| 2 | Codex 0.180.0 | try | Scriptable effort, approval review default |
| 3 | Software-factory code gate | try | Guard replay reproduced, misses named |
| 4 | Claude Code session moves | try | Portability checks already installed |
| 5 | Agensh 1.5 | watch | Leaderless teams, vendor-run sample |
| 6 | Hermes Agent v1.1.0 | watch | Per-tool permissions, second harness |
| 7 | Tendly | watch | Official CLIs, unsandboxed by design |
| 8 | Alma | watch | Phone replies, relay unreviewed |
| 9 | Perplexity for Engineering | watch | Model switching behind paid plans |
| 10 | Replit acquires Cline | watch | Open harness, new owner |
| 11 | Qwen Code 0.32.0 | watch | Swarm runtime still experimental |
| 12 | Ohmywired | watch | Sender envelopes, zero adoption |
| 13 | Kimi K3.2 Flash | watch | Cheap subagent shape, API pending |
| 14 | OpenAI Voyager and GPT-Ada | watch | Partner-gated, no individual route |

Agents picks split 3 try and 8 watch. Models and evals split 1 try and 2 watch.

## Check defaults before adding harnesses

1. [Claude Opus 5.6 and Sonnet 5.6](https://www.anthropic.com/claude-opus-5-6-and-sonnet-5-6) became Claude Code defaults in 2.1.354 on 21 December. Token prices stayed flat at $4/$20 per million for Opus and $2/$10 for Sonnet, input and output. Saved 5.5 effort settings do not carry over; effort starts at medium.

Anthropic states Sonnet 5.6 costs about a tenth more at Claude Code default effort, despite the flat token price. Safeguards can also redirect some biology, cyber and crypto work to earlier models. Vendor benchmark figures stay out of the verdict: task counts and checker detail were not stated on the page read.

Reset effort deliberately, then run one familiar task before trusting either default. Keep the change only if output quality holds at the effort level actually paid for.
**Verdict: try first, 1. Claude Opus 5.6 and Sonnet 5.6** · Effort: 15 min · Evidence: vendor

2. [Codex 0.180.0](https://github.com/openai/codex/releases/tag/rust-v0.180.0) shipped stable on 23 December with scriptable control. `codex exec` and review gained `--effort`; local exec gained verbosity, reasoning-summary, service-tier and approval-reviewer controls. Eligible workspace-write sessions now default to automatic approval review.

Explicit reviewer choices and managed policies still win over that default. The countercase is silent behaviour change: a script that relied on manual approval pauses may now proceed under review. Pin effort in one script, run it on a disposable repo, and inspect the approval path before wider use.
**Verdict: try second, 2. Codex 0.180.0** · Effort: 15 min · Evidence: primary changelog

3. [Software-factory](https://github.com/itguruhaseeb/software-factory) puts a plain-code gate between parallel builders and done. Version 0.3.1 was sandbox-tested on 26 December: the guard blocked 42 of 44 must-block calls and allowed 34 of 34 must-allow calls, across 3 runs. Those 78 calls are author-written, so probe overlap is total.

The two misses matter: a script-file push and data in a GET address passed. The README states the guard is not a security boundary, and no live-model run is recorded for this release. Run `factory demo` after inspecting the pinned install; keep it away from a real repo until a live run exists.
**Verdict: try third, 3. Software-factory code gate** · Effort: 15 min · Evidence: repo, sandbox-tested

4. [Claude Code session moves](https://claude.com/changelog/also-shipped-december-14-2026) cost nothing beyond checking gates. `/desktop` copies a session to Claude Desktop only for API-key or Console sign-ins, and asks before copying. VS Code can restore older messages in compacted sessions; fullscreen gained text selection and link opening.

Subscription sign-ins miss the `/desktop` path, so the win depends on account type. Check the sign-in first, then test one long session in VS Code. Five minutes settles whether the feature exists in a given setup.
**Verdict: try, 4. Claude Code session moves** · Effort: 5 min · Evidence: primary changelog

## Ten watches, each gated on evidence

| Pick | Verdict | Effort | Evidence | Promote when |
|---|---|---|---|---|
| 5. [Agensh 1.5](https://github.com/microsoft/Agensh) | watch | commitment | measured vendor | Independent run beats one agent at equal agent-hours |
| 6. [Hermes Agent v1.1.0](https://github.com/NousResearch/hermes-agent) | watch | half-day | primary changelog | Independent reports on per-tool permissions |
| 7. [Tendly](https://github.com/wnzzer/tendly) | watch | 1 hour | repo | Security review covers the unsandboxed surface |
| 8. [Alma](https://github.com/yetone/alma) | watch | 1 hour | repo | First formal release and relay review |
| 9. [Perplexity for Engineering](https://www.perplexity.ai/hub/blog/introducing-perplexity-for-engineering) | watch | 1 hour | vendor | Trial route or independent harness comparison |
| 10. [Replit acquires Cline](https://replit.com/news/replit-acquires-cline) | watch | 15 min | vendor | First post-acquisition release changes permissions |
| 11. [Qwen Code 0.32.0](https://github.com/QwenLM/qwen-code) | watch | 1 hour | primary changelog | Swarm runtime leaves experimental |
| 12. [Ohmywired](https://github.com/ohmywired/omw) | watch | 1 hour | repo | Tagged release and independent users |
| 13. [Kimi K3.2 Flash](https://www.kimi.ai/blog/kimi-k3-2-flash) | watch | 15 min | vendor | API opens with published rate limits |
| 14. [OpenAI Voyager and GPT-Ada](https://community.openai.com/t/introducing-openai-voyager-and-gpt-ada/1444596) | watch | unknown until docs checked | vendor | General Codex or API access with pricing |

Microsoft Research compared 16 agents for 6 hours against 1 agent for 96 hours, equal 96 agent-hours, on five hardest ProgramBench tasks. Exact pass figures sit in paper figures, not the README text, so no percentage carries the watch.

## Permission design split the new harnesses

Defaults moved inside installed tools: Claude model and effort, Codex approval review. New surfaces wrapped existing CLIs for phone steering, including Tendly and Alma. Identity and permission design separated serious harnesses from demos.

Hermes added allow, ask and deny per tool. Ohmywired envelopes name the sender from the sending process, so agent words never pass as user input. Against that, Ling-Harness shipped without a permission system, and Tendly warns that anyone reaching it has user permissions.

Replit acquired Cline while keeping Apache 2.0, and Perplexity pitched one harness across frontier models. The open question is whether ownership and routing simplify a setup, or add another account holding sign-ins and quota.

## Last week's permission thesis aged well

The 20 December verdict said permission defaults mattered more than model choice. Codex automatic approval review, Hermes per-tool rules and Ohmywired sender envelopes strengthened that call within one week. Ling-Harness and Tendly showed the opposite default still shipping.

Gemini Helium aged neutrally: no independent test or reader result landed, so the scoped-subagent try stays unproven. Orca and cospan produced no material delta in this window, so both watches stale rather than resolve. A watch with no new evidence should not climb the ranking on age.

The flagship prediction also held, narrowly. Software-factory claimed code decides done; the sandbox replay kept that verdict at try for the demo, with two named guard misses. Revisit falls on 2 January 2027, or sooner if a live-model run is published.

## Next week turns on three triggers

- Kimi K3.2 Flash API access, planned at $0.30/$1.20 per million tokens, would make the cheap-subagent test runnable.
- A first Alma formal release, or a relay security review, would separate product from launch spike.
- Codex 0.181.0 leaving alpha with narrative notes would show whether approval defaults expand or retreat.

## Skips that signal the bar

- [NerfCheck Claude Code spike](https://www.nerfcheck.com/incidents/claude-code-spike-2026-12-22): aggregator claim, no primary confirmation.
- [jcode speed reel](https://www.instagram.com/reel/DhRUhZMC7MO/): social speed claim, no primary checked.
- [MAO orchestration reel](https://www.instagram.com/reel/DhQN6Yjgf_u/): promo layer, no primary evidence read.
- [AgentMBX](https://github.com/kryptobaseddev/agentmbx): alpha, source-available licence, overlaps Ohmywired.
- [Relais](https://github.com/DimitriBouriez/relais): Linux-only, one star, overlaps Tendly.
- [Memro](https://github.com/memrohq/memro): noncommercial licence, heavy stack, inconsistent benchmark counts.
- [Shift](https://github.com/chen9965/shift): self-reported benchmark, star-integrity caveat.
- Grok 4.8 announcement: social claim, no model card or price.
- [Ultracode 100 agents reel](https://www.instagram.com/reel/Dhb-2WXujHt/): social claim, no primary delta.
- [zlink software-factory](https://github.com/zlink-cloudtech/software-factory): name collision, no primary read.

**Method and evidence**

Window checked: 21-27 December 2026, seven daily briefs, 63 items. One try was sandbox-tested; vendor figures without checker detail were excluded from verdicts. Independent harness tests would change more verdicts than another launch.

Reset Claude effort first, then pin Codex effort in one script; success is both settings surviving a fresh session.
