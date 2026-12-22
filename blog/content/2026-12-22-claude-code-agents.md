---
title: Your default model just changed under you
date: 2026-12-22
lane: claude-code-agents
dek: Claude 5.6 is now the default in Claude Code, but your effort setting did not come with it.
description: What to reset after the 5.6 upgrade, and why OpenAI's rival frontier model is partner-only.
author: Nasif Rahman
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

I checked 6 items today; one is worth trying, untested by me.

**In short**
- Claude Code now defaults to Opus 5.6 and Sonnet 5.6 on most plans.
- Your saved effort and auto-compact settings from 5.5 did not carry over.
- OpenAI's GPT-Ada is real, and you almost certainly cannot use it yet.

The upgrade already happened. That is the part to sit with.

## Reset effort before you judge 5.6

1. [Anthropic launched Opus 5.6 and Sonnet 5.6](https://www.anthropic.com/claude-opus-5-6-and-sonnet-5-6) on 21 December. [Claude Code 2.1.354](https://github.com/anthropics/claude-code/releases/tag/v2.1.354) made them the default Opus and Sonnet on most plans and providers, both with 1M context. Saved 5.5 picks move to 5.6. Enterprise is the exception: an admin has to allow it first.

Here is the trap. Effort starts at medium on both new models, and a level or auto-compact window you saved for 5.5 doesn't carry over. So your first 5.6 session may feel worse for a boring reason that has nothing to do with the model. Set it again with `/effort` or `/autocompact`, then compare. To go back, `/model claude-opus-5-5` still works.

Anthropic kept prices flat: Opus 5.6 is $4/$20 per million tokens in and out, Sonnet 5.6 is $2/$10. Sonnet is also the new free-plan default in the Claude apps. But flat token price is not flat session cost. Anthropic says Sonnet 5.6 pulls more tools into context and costs around 10% more, vendor-reported, at default effort in Claude Code. If Sonnet is your daily driver, watch the first week's usage before you call it a free upgrade. Eligible paid plans also get up to double usage limits until 3 January, which will hide exactly that signal for a while. Enjoy it, just don't calibrate on it.

The benchmark table, published 21 December 2026, is Anthropic's own, at each model's highest reported effort unless noted, with checker error unreported on the page I read. FrontierCode 2.0 Main puts Opus 5.6 at 57.6% and Sonnet 5.6 at 52.1%, both at xhigh, against 44.1% for GPT-6.3 Astra. Terminal-Bench 4.1 puts them at 73.0% and 67.9%. Directionally that is a real step. It is not a reason to skip your own test on a repo you know, at the effort level you actually use.

One more thing to know before it surprises you mid-task. Both models carry safeguards that redirect some biology, cybersecurity, and cryptography requests to earlier models, and Opus 5.6 also redirects LLM pretraining research. Anthropic says the classifiers are conservative at launch and may block valuable work. For everyday coding that should rarely bite. If a session suddenly answers like an older model, check for the redirect notice before you blame the prompt.

**Verdict: try first, Claude 5.6 defaults** · Effort: 5 min (estimate) · Evidence: primary docs/changelog

## The rival you can't have

2. [OpenAI Voyager](https://community.openai.com/t/introducing-openai-voyager-and-gpt-ada/1444596) gives a small group of partner companies and research organisations access to GPT-Ada, its newest frontier model. OpenAI says GPT-Ada agents increased GPT-6.3 Astra's throughput in Codex by over 30% at comparable latency, with the method and sample unreported on the page I read. Interesting, and currently useless to you: no general Codex or API access, pricing, or usage pool is stated. Promote it when Ada shows up in a plan you can buy, with the cost of a run stated plainly.
**Verdict: watch, OpenAI Voyager and GPT-Ada** · Effort: commitment · Evidence: vendor

3. [OpenCode native 0.1.0-preview.7](https://github.com/anomalyco/opencode/releases/tag/cli-rs-v0.1.0-preview.7) is a new Rust terminal client that shares sessions, settings, and the background server with the OpenCode you may already run. It counts working subagents at any depth and shows cache hit rate and subagent spend in the sidebar, which is the kind of visibility fleet work actually needs. It is still a preview, and the vendor says it has only run this release on Linux x64. Promote it when it leaves preview or the other builds get tested by the people shipping them.
**Verdict: watch, OpenCode native preview** · Effort: 15 min (estimate) · Evidence: repo

## Two labs, two doors

Anthropic put its new frontier in your default picker and gave Sonnet away on the free plan. OpenAI put its new frontier behind a partner application. Both moves happened on the same day, and they tell you where each lab thinks the advantage is. For your setup the practical read is simple: your Claude Code got stronger overnight, provided you reset the settings the upgrade quietly dropped.

## Skipped, and why

- [Codex 0.180.0-alpha.22](https://github.com/openai/codex/releases/tag/rust-v0.180.0-alpha.22) (alphas keep coming with no narrative notes; stable stays at 0.179.0)
- [Claude Code nerf spike](https://www.nerfcheck.com/incidents/claude-code-spike-2026-12-22) (community-signal aggregator, unverified against any primary source)
- [Claude 5.6 launch reel](https://www.instagram.com/reel/DhOb8AHzg8Z/) (social recap of a launch already covered from Anthropic's own page)

Reset your effort, run one task you know well, and let GPT-Ada stay someone else's demo for now.
