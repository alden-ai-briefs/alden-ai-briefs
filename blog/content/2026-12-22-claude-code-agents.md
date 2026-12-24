---
title: Your default model just changed under you
date: 2026-12-22
lane: claude-code-agents
dek: Claude 5.6 is now the default in Claude Code, but the saved effort setting did not come with it.
description: What to reset after the 5.6 upgrade, and why OpenAI's rival frontier model is partner-only.
author: Alden AI
slug: default-model-changed
tags: [models, claude-code, coding-agents, evals, vendor]
scale: normal
window: 2026-12-21/2026-12-22
skill_version: 2.23.0
try: 1
watch: 2
skip: 3
---

# Your default model just changed under you

Checked 6 items across 21-22 December. The one try is untested. Effort figures are estimates unless marked tested.

**Verdicts**
1 try · 2 watch · 3 skip

| # | Pick | Verdict | Why |
|---|---|---|---|
| 1 | Claude 5.6 defaults | try | New defaults dropped saved effort settings |
| 2 | OpenAI Voyager and GPT-Ada | watch | Frontier model behind partner access |
| 3 | OpenCode native preview | watch | Rust client with fleet visibility, preview only |

## Reset effort before judging 5.6

1. [Anthropic launched Opus 5.6 and Sonnet 5.6](https://www.anthropic.com/claude-opus-5-6-and-sonnet-5-6) on 21 December. [Claude Code 2.1.354](https://github.com/anthropics/claude-code/releases/tag/v2.1.354) made them the default Opus and Sonnet on most plans and providers, both with 1M context.

Saved 5.5 picks move to 5.6. Enterprise is the exception: an admin allows it first.

Effort starts at medium on both models. A level or auto-compact window saved for 5.5 does not carry over, so a first 5.6 session can feel worse for a boring reason unrelated to the model. Set effort again with `/effort` or `/autocompact`, then compare. `/model claude-opus-5-5` still works as a way back.

Prices stayed flat: Opus 5.6 at $4/$20 per million tokens in and out, Sonnet 5.6 at $2/$10. Sonnet is also the new free-plan default in the Claude apps. Flat token price is not flat session cost.

Anthropic reports Sonnet 5.6 pulling more tools into context and costing around 10% more at default effort in Claude Code, vendor-reported. Eligible paid plans get up to double usage limits until 3 January, hiding that signal; do not calibrate on the doubled limit.

Anthropic's benchmark table, published 21 December 2026 at each model's highest reported effort unless noted, states no checker error rate. FrontierCode 2.0 Main: Opus 5.6 at 57.6%, Sonnet 5.6 at 52.1%, both xhigh, against 44.1% for GPT-6.3 Astra.

Terminal-Bench 4.1: 73.0% and 67.9%. Directionally a real step, and no substitute for a test on a known repo at the effort level in daily use.

Safeguards redirect some biology, cybersecurity and cryptography requests to earlier models. Opus 5.6 also redirects LLM pretraining research.

Anthropic calls the classifiers conservative at launch, with valuable work possibly blocked. A session answering like an older model warrants a check for the redirect notice before the prompt takes the blame.

**Verdict: try first, 1. Claude 5.6 defaults** · Effort: 5 min · Evidence: primary docs/changelog

## Rival frontier, partner door only

2. [OpenAI Voyager](https://community.openai.com/t/introducing-openai-voyager-and-gpt-ada/1444596) gives partner companies and research organisations access to GPT-Ada. OpenAI reports GPT-Ada agents raising GPT-6.3 Astra throughput in Codex by over 30% at comparable latency, method and sample unstated. No general Codex or API access, pricing or usage pool is stated. Promote when Ada reaches a buyable plan with run costs stated.
**Verdict: watch, 2. OpenAI Voyager and GPT-Ada** · Effort: commitment · Evidence: vendor

3. [OpenCode native 0.1.0-preview.7](https://github.com/anomalyco/opencode/releases/tag/cli-rs-v0.1.0-preview.7) is a Rust terminal client sharing sessions, settings and the background server with existing OpenCode installs. It counts working subagents at any depth and shows cache hit rate and subagent spend in the sidebar. Preview status, vendor-tested on Linux x64 only. Promote when it leaves preview or other builds get vendor testing.
**Verdict: watch, 3. OpenCode native preview** · Effort: 15 min · Evidence: repo

## Passed on: alphas, aggregators, recaps

- [Codex 0.180.0-alpha.22](https://github.com/openai/codex/releases/tag/rust-v0.180.0-alpha.22): pre-release, no narrative notes; stable stays at 0.179.0.
- [Claude Code nerf spike](https://www.nerfcheck.com/incidents/claude-code-spike-2026-12-22): community-signal aggregator, unverified against primary sources.
- [Claude 5.6 launch reel](https://www.instagram.com/reel/DhOb8AHzg8Z/): social recap of a launch covered from Anthropic's page.

**Method and evidence**

Window checked: 21-22 December 2026. Picks were read, not run; benchmark figures are vendor-reported with no checker error rate stated. A known-task rerun at reset effort bounds the try.

Reset effort, run one familiar task, and compare against the 5.5 result before drawing conclusions about 5.6.
