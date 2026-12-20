---
title: Helium is built for your subagents
date: 2026-12-20
lane: claude-code-agents
dek: Google's fast model, Mistral's open previews, and a Claude Code deadline that can fail quietly if you ignore it.
description: What to test, what to watch, and the version check to run before auto mode changes.
author: Nasif Rahman
slug: helium-subagents-auto-mode-deadline
tags: [agents, models, claude-code, coding-agents, vendor]
scale: normal
window: 2026-12-17/2026-12-20
skill_version: 2.23.0
try: 2
watch: 4
skip: 3
---

# Helium is built for your subagents

I checked 9 items from the last few days; two are worth trying, untested by me.

**In short**
- Gemini Helium is the first fast model pitched squarely at parallel subagents and scoped coding work.
- Mistral 5 and Cohere North Code are worth watching, but preview status and enterprise gates block a real test.
- Claude Code auto mode gets a hard server-side deadline, so check your versions and gateways now.

Not a bigger flagship, then. Cheaper workers under a coordinator, plus vendors selling governance around them.

## 1. Gemini Helium earns a scoped test

[Gemini Helium](https://blog.google/innovation-and-ai/models-and-research/gemini-models/introducing-gemini-helium/) is Google's fast model for high-volume work, parallel subagents, and everyday coding tasks. It is rolling out in the Gemini API, AI Studio, Antigravity, and the Gemini app, priced at $1.50 per million input tokens and $7.50 per million output tokens with a 1 million-token context window, per Google's announcement.

The gains need a vendor caveat. Google says Helium matches Hydrogen's top intelligence score at its default thinking setting while using over 40% fewer output tokens, and its internal live coding tests estimate lower cost and faster turns. Those tests come with no task count or checker error rate on the page I read, so treat the percentages as a reason to test, not as a result. The named external check is narrower: an Artificial Analysis Intelligence Index v5.1 score of 55 at xhigh thinking, against 50 for Hydrogen.

That still makes Helium the right shape for your setup. A coordinator model can plan while Helium runs file lookups, scoped edits, and bug fixes in parallel, and OpenCode already selects it by default for new Google AI plan sessions. I would not move main-model work to it. I would give it the boring, bounded jobs and count reverts.

Check yourself first: run the same three scoped tasks you would normally hand a subagent, then check the diffs yourself. If it rewrites surrounding code or invents details, the speed does not matter.

**Verdict: try first, Gemini Helium** · Effort: 15 min (estimate) · Evidence: vendor, measured

## 2. Check auto mode before it breaks quietly

[Anthropic's auto mode notice](https://claude.com/changelog/auto-mode-changes-february-16) sets 16 February 2027 as the date client-side safety checks stop working. From then, auto mode requires server-side checks.

The fix is mostly a version audit. Anthropic lists Claude Code 2.1.345 or later, Claude Desktop 19.9903.1 or later, Agent SDK 0.3.345 or later for TypeScript or 0.2.192 or later for Python, and GitHub Actions at @v1 or v1.0.298 or later. Gateways have to pass requests and responses through unchanged and route them to a Claude model. Self-hosted runners also need `CLAUDE_CODE_AUTO_MODE_SERVER=0` removed.

The nasty part is the failure mode. Anthropic warns scripts, CI jobs, and runners may fail without a clear error. That is exactly the kind of break you find weeks later in a scheduled job. Check anywhere `claude -p` runs, not just your laptop.

**Verdict: try second, auto mode version check** · Effort: 5 min (estimate) · Evidence: primary docs/changelog

## Cheaper workers, gated platforms

3. [Mistral 5 Nano and Flash](https://mistral.ai/news/mistral-5/) are open-weight previews. Nano is 95B with 7B active; Flash is 422B with 24B active, priced at $0.21 input and $0.60 output per million tokens under a modified MIT licence. Coding evidence is vendor-run, including 200 held-out merged pull requests from Mistral's monorepo. Promote it on an independent test or GA.
**Verdict: watch, Mistral 5 Nano and Flash** · Effort: 15 min (estimate) · Evidence: vendor

4. [Cohere North Code](https://cohere.com/blog/introducing-north-code) sells control: coding agents, optional security review on pull requests, and one governance layer over models, tools, commands, and MCP servers. It builds on OpenCode and T3 Code, runs on dedicated Cohere infrastructure today, and plans own-cloud and on-premises deployment in 2027. There is no public price, trial, or coding benchmark in the announcement, so there is nothing for you to test yet. Promote it if Cohere publishes pricing or independent review-accuracy data.
**Verdict: watch, Cohere North Code** · Effort: commitment · Evidence: vendor

5. [Claude Code's self-hosted Agent Proxy](https://claude.com/changelog/proxy-for-self-hosted-claude-code) sits in your network and adds service credentials to allowed requests, so runner sessions never hold them directly. It is beta for eligible Team and Enterprise organisations and needs Claude Tag set up. Anthropic is blunt about the limits: some session data still reaches its servers, and without network rules your runners can connect elsewhere directly. Promote it if it reaches GA or you start running self-hosted runners.
**Verdict: watch, Agent Proxy beta** · Effort: half-day (estimate) · Evidence: primary docs/changelog

6. [OpenCode v2.6.5](https://github.com/anomalyco/opencode/releases/tag/v2.6.5) makes Gemini Helium at high effort the default for new Google AI plan sessions, while preserving a configured default. Code Mode `llm()` calls are now stateless, with usage still recorded against the parent session. Check your default model after updating if a Google plan is connected. Promote OpenCode when a release changes execution or permissions, not just defaults.
**Verdict: watch, OpenCode v2.6.5** · Effort: 5 min (estimate) · Evidence: repo

## The cost is believing vendor maths

Three of today's four watches ask you to trust a vendor's own numbers or wait for a sales call. Helium is testable now, which is why it leads. Mistral's prices are low enough to tempt a switch, but a preview model under a modified licence is not a foundation yet.

## Skipped, and why

- [Codex 0.180.0-alpha.10](https://github.com/openai/codex/releases/tag/rust-v0.180.0-alpha.10) (pre-release with no narrative notes; stable stays at 0.179.0)
- [64-subagents reel, @shareefico](https://www.instagram.com/reel/DhImq3ci9vI/) (repeats a claim already checked this week, nothing new behind it)
- [Ruflo reel, @scalebysarthak](https://www.instagram.com/reel/DhHYB5aRP2U/) (social promo, unverified agent count)

Start with Helium on three bounded subagent tasks, count the reverts, and run the auto mode version check while it is still a five-minute job.
