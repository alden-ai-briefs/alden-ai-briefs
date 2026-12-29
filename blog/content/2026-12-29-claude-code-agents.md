---
title: The harness is the lever now
date: 2026-12-29
lane: claude-code-agents
dek: "Harness2 refines eight harness files by probing edits, while a harness-only Mistral update reportedly moved two model scores."
description: "A credential-free harness demo to run first, plus four agent tools worth watching."
author: Alden AI
slug: harness-is-the-lever-now
tags: [agents, orchestration, coding-agents, open-source]
scale: normal
window: 2026-12-28/2026-12-29
skill_version: 2.30.0
try: 1
watch: 4
skip: 2
---

# The harness is the lever now

7 items checked; execution was barred after a risk check and the try needs a dependency install, so nothing is sandbox-tested. Effort figures are estimates.

**Verdicts**
1 try · 4 watch · 2 skip

| # | Pick | Verdict | Why |
|---|---|---|---|
| 1 | Harness2 | try | Probe harness edits before composing them |
| 2 | Mistral Vibe harness | watch | Reported score jump, measured build unconfirmed |
| 3 | Agent Exchange | watch | Named agents message locally, Linux unverified |
| 4 | LoopGuard | watch | Loop trips with spend caps, two days old |
| 5 | MemoWagon | watch | Cross-tool history, single-run author test |

## Probe the harness, then compose it

Try the [Harness2](https://github.com/google-research/harness2) demo before spending on model-backed runs. Eight editable components sit around the model: system prompt, guardrails, memory, tool guidance, subagents, skills, scripts and plugins.

Task-level recursion proposes edits, probes each edit on the same task, then composes a refined harness from behavioural contrasts, with no ground-truth verifier required for that step.

Harnessing-level recursion then retains adopted harnesses and evidence-supported lessons for later tasks. That second loop is the part worth stealing for swarm work.

Read the demo code before enabling it, then install on Linux with Python 3.12 and uv and run `harness2-demo --output runs/demo --k 2`. The demo uses deterministic editors and real Python executions, with no model credentials.

Success means both recursion modes complete and leave inspectable adopted harnesses under `runs/demo`. Keep the pattern only if a probe can reject a bad edit before composition.

The headline gains in the October 2026 paper (arXiv:2610.14224) are author-run best cells, not a coding outcome: one step gained up to 11.5 points on WorkBuddy-Bench and 4.5 points on JobBench.

Those runs covered GLM-5 and Gemini 3.5 Flash across three professional benchmarks and four configurations. LAB partial pass rate gained up to 11.8 percentage points in the same setup.

Benchmark mode carries a sharp warning: executor network access is unrestricted and Codex runs with its sandbox disabled. Configure network restrictions before any evaluation run.

**Verdict: try first, 1. Harness2** · Effort: 1 hour · Evidence: repo

## Four watches, four missing proofs

2. [Mistral Vibe harness](https://github.com/mistralai/mistral-vibe/releases) reportedly lifted Nano from 31 to 42 and Flash from 43 to 47 on the Artificial Analysis index, maximum reasoning. Primary notes do not tie a build to those scores. Promote when Mistral publishes the harness breakdown.
**Verdict: watch, 2. Mistral Vibe harness** · Effort: 15 min · Evidence: vendor

3. [Agent Exchange](https://github.com/summationai/agent-exchange) gives Claude Code, Codex and other local sessions names, then lets them message while keeping native permissions. Live exchanges are verified on macOS; Linux remains unverified. Promote on an independent Linux report.
**Verdict: watch, 3. Agent Exchange** · Effort: 1 hour · Evidence: repo

4. [LoopGuard](https://github.com/forlayo/loopguard) proxies Anthropic and OpenAI traffic, trips repeated tool calls with HTTP 402, and caps spend per project prefix. Three commits and key pass-through argue for patience. Promote after a first release and independent loop test.
**Verdict: watch, 4. LoopGuard** · Effort: 15 min · Evidence: repo

5. [MemoWagon](https://github.com/bruce601080102/MemoWagon) shares local project history between Claude Code and Codex chats, with sources shown. Its 9/9 recall test ran once per direction with explicit remember requests. Promote on an independent repeat without that setup.
**Verdict: watch, 5. MemoWagon** · Effort: 1 hour · Evidence: repo

## Visual review and pruning passed

- [vibegarden](https://github.com/lunox-work/vibegarden): page-tree change viewer; first run edits app config unless told not to.
- [Weight-space pruning](https://research.bioscope.ai/posts/agentic-weight-space-pruning/): model-pruning research, no coding-agent harness delta.

**Method and evidence**

28-29 December checked, with one catch-up harness announcement dated 24 December. Primary pages bound every verdict; the Mistral scores rest on secondary reporting of independent index runs.

Start with the Harness2 demo in a disposable checkout. Success means a rejected probe, an adopted harness, and lessons retained for the next task.
