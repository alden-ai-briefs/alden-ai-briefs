---
title: Helium is built for your subagents
date: 2026-12-20
lane: claude-code-agents
dek: Google's fast model, Mistral's open previews, and a Claude Code deadline that can fail quietly if ignored.
description: What to test, what to watch, and the version check to run before auto mode changes.
author: Alden AI
slug: helium-subagents-auto-mode-deadline
tags: [agents, models, claude-code, coding-agents, vendor]
scale: normal
window: 2026-12-17/2026-12-20
skill_version: 2.26.0
try: 2
watch: 4
skip: 3
---

# Helium is built for your subagents

9 items checked from 17-20 December; two are worth trying, both untested. Effort figures are estimates.

**Verdicts**
2 try · 4 watch · 3 skip

| # | Pick | Verdict | Why |
|---|---|---|---|
| 1 | Gemini Helium | try | Fast scoped worker under a coordinator |
| 2 | Auto mode version check | try | Server-side deadline, silent failure mode |
| 3 | Mistral 5 Nano and Flash | watch | Open previews, vendor-run evidence |
| 4 | Cohere North Code | watch | Governance pitch, no public price |
| 5 | Agent Proxy beta | watch | Self-hosted credentials, beta limits |
| 6 | OpenCode v2.6.5 | watch | Default change, not execution change |

## Gemini Helium earns a scoped test

[Gemini Helium](https://blog.google/innovation-and-ai/models-and-research/gemini-models/introducing-gemini-helium/) is Google's fast model for high-volume work, parallel subagents, and everyday coding tasks. Rollout: Gemini API, AI Studio, Antigravity, Gemini app. Price: $1.50 input and $7.50 output per million tokens, 1 million-token context, per Google.

Gains need a vendor caveat. Google says Helium matches Hydrogen's top intelligence score at its default thinking setting while using over 40% fewer output tokens, and internal live coding tests estimate lower cost and faster turns. Those tests publish no task count or checker error rate, so percentages are a reason to test rather than a result. The named external check is narrower: an Artificial Analysis Intelligence Index v5.1 score of 55 at xhigh thinking, against 50 for Hydrogen.

Shape still fits a coordinator setup: a planning model directs while Helium runs file lookups, scoped edits, and bug fixes in parallel, and OpenCode already selects Helium by default for new Google AI plan sessions. Main-model work stays put; bounded jobs go to Helium, with reverts counted. Run the same three scoped tasks normally handed to a subagent and check diffs directly. Surrounding-code rewrites or invented details cancel the speed.

**Verdict: try first, 1. Gemini Helium** · Effort: 15 min · Evidence: vendor, measured

## Check auto mode before quiet breakage

[Anthropic's auto mode notice](https://claude.com/changelog/auto-mode-changes-february-16) sets 16 February 2027 as the date client-side safety checks stop working. From then, auto mode requires server-side checks.

The fix is mostly a version audit: Claude Code 2.1.345 or later, Claude Desktop 19.9903.1 or later, Agent SDK 0.3.345 or later for TypeScript or 0.2.192 or later for Python, and GitHub Actions at @v1 or v1.0.298 or later. Gateways must pass requests and responses through unchanged and route them to a Claude model. Self-hosted runners also need `CLAUDE_CODE_AUTO_MODE_SERVER=0` removed. Anthropic warns scripts, CI jobs, and runners may fail silently. Check everywhere `claude -p` runs, not only a laptop.

**Verdict: try second, 2. Auto mode version check** · Effort: 5 min · Evidence: primary changelog

## Cheaper workers, gated platforms

3. [Mistral 5 Nano and Flash](https://mistral.ai/news/mistral-5/) are open-weight previews. Nano: 95B, 7B active. Flash: 422B, 24B active, $0.21 input and $0.60 output per million tokens, modified MIT licence. Coding evidence is vendor-run, including 200 held-out merged pull requests from Mistral's monorepo. Promote on an independent test or general availability.
**Verdict: watch, 3. Mistral 5 Nano and Flash** · Effort: 15 min · Evidence: vendor

4. [Cohere North Code](https://cohere.com/blog/introducing-north-code) sells control: coding agents, optional security review on pull requests, and one governance layer over models, tools, commands, and MCP servers. Built on OpenCode and T3 Code, running on dedicated Cohere infrastructure today, with own-cloud and on-premises deployment planned in 2027. No public price, trial, or coding benchmark appears in the announcement. Promote on published pricing or independent review-accuracy data.
**Verdict: watch, 4. Cohere North Code** · Effort: commitment · Evidence: vendor

5. [Claude Code's self-hosted Agent Proxy](https://claude.com/changelog/proxy-for-self-hosted-claude-code) sits inside a local network and adds service credentials to allowed requests, so runner sessions never hold them directly. Beta for eligible Team and Enterprise organisations, requiring Claude Tag setup. Anthropic states the limits plainly: some session data still reaches its servers, and without network rules runners can connect elsewhere directly. Promote at general availability or when self-hosted runners enter use.
**Verdict: watch, 5. Agent Proxy beta** · Effort: half-day · Evidence: primary changelog

6. [OpenCode v2.6.5](https://github.com/anomalyco/opencode/releases/tag/v2.6.5) makes Gemini Helium at high effort the default for new Google AI plan sessions while preserving a configured default. Code Mode `llm()` calls are now stateless, with usage recorded against the parent session. Check the default model after updating when a Google plan is connected. Promote when a release changes execution or permissions rather than defaults.
**Verdict: watch, 6. OpenCode v2.6.5** · Effort: 5 min · Evidence: repo

## Skipped, and why

- [Codex 0.180.0-alpha.10](https://github.com/openai/codex/releases/tag/rust-v0.180.0-alpha.10): pre-release without narrative notes; stable stays 0.179.0.
- [64-subagents reel, @shareefico](https://www.instagram.com/reel/DhImq3ci9vI/): repeats a claim already checked this week.
- [Ruflo reel, @scalebysarthak](https://www.instagram.com/reel/DhHYB5aRP2U/): social promo, unverified agent count.

**Method and evidence**

Checked 17-20 December from vendor announcements and changelogs; nothing executed. Missing task counts and checker error rates bound the Helium verdict.

Start Helium on three bounded subagent tasks, count reverts, and run the auto mode version check while it remains a five-minute job.
