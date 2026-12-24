---
title: Claude Code can now test its own review rules
date: 2026-12-17
lane: claude-code-agents
dek: "/eval-builder scores a REVIEW.md change against past PRs; without enough real history, the grade means little."
description: "Two gated tries, neither tested here: grade review rules on PR history, and bound a long run before it spends."
author: Alden AI
slug: claude-code-test-its-own-review-rules
tags: [claude-code, codex, coding-agents]
scale: big
window: 2026-12-14/2026-12-17
skill_version: 2.26.0
try: 2
watch: 6
skip: 7
---

# Claude Code can now test its own review rules

15 items checked (releases, repos, posts), 14-17 December, primary sources first. Neither try was tested: `/eval-builder` needs a paid subscription with telemetry on, and Claude Code is not installed here; Persistent needs an eligible-plan sign-in and a usage budget. Effort figures are estimates.

**Verdicts**
2 try · 6 watch · 7 skip

| # | Pick | Verdict | Why |
|---|---|---|---|
| 1 | Claude Code /eval-builder | try | Grades review rules against real PR history |
| 2 | Codex Persistent mode | try | Long steerable runs, bounded before starting |
| 3 | cospan | watch | Cross-vendor handoff, reliability unshown |
| 4 | Orca | watch | Permission bypass pre-filled at launch |
| 5 | Omnigent v0.26.0 | watch | Genie defaults to full access |
| 6 | Cross-session messaging | watch | Text messaging, not orchestration |
| 7 | SSH sessions in Claude Desktop | watch | Generally available for trusted machines |
| 8 | Voice conversations beta | watch | Web and desktop only so far |

## Review rules measured beat rules argued

Start with `/eval-builder`, not another prompt tweak. It arrived in 2.1.347 on 14 December as a subscriber beta, per the [Claude Code changelog](https://code.claude.com/docs/en/changelog), testing `/code-review` rules against historical PRs. The same release added a prompt to allow an auto-mode-blocked action when Claude stops (`ctrl+x o` once, `ctrl+x y` always, for a terminal command). Two days later, auto mode connected directly to Anthropic also began asking about a command blocked inside a subagent once the subagent finishes.

The score means something only with PR history worth replaying. The [eval-builder docs](https://code.claude.com/docs/en/eval-builder) score Recall over known bugs, not PRs: a PR can carry several, and a bug counts as caught only when more than half of its three default reviews rate it important. Noise is average comments per healthy PR, nits included. Both slices come from the same history, so a better score can mean overfitting old PRs rather than catching new bugs. Three PRs cannot separate rule from luck. The docs' starting line is at least 20 bug-introducing PRs plus as many healthy ones, with about a third held back as a final check.

Gates: subscription only, since API keys are not supported, so remove `ANTHROPIC_API_KEY` first. Telemetry must stay on, version v2.1.346 or later, a full clone, and a session model other than Claude Opus 5. HIPAA orgs are excluded; native Windows needs Git Bash. Each run's shown cost limit can be exceeded. Revisit by 14 January 2027, or sooner if the feature leaves beta.

**Verdict: try, 1. Claude Code /eval-builder** · Effort: 1 hour, plus usage · Evidence: primary changelog

## Longer runs make permission plumbing the product

Give Codex Persistent mode one bounded, steerable job first. [Codex 0.178.0 in OpenAI's changelog](https://learn.chatgpt.com/docs/changelog), 15 December, defaults eligible new chats with no model configured to GPT-6.3 Astra. Persistent mode in supported chats works through `/goal` on its own, then the task, `/persistent` to toggle, and Tab to steer mid-turn, even while the run sleeps. OpenAI's launch post says Persistent work can run for hours, sometimes more than a day, and the beta API guide warns it can increase token usage and cost [vendor claim, verified as stated]. Hours claim duration, not reliability.

Pick one avoided refactor, write what done looks like before `/goal`, check spending first, steer with Tab if the run drifts, and review the end state rather than the hours. One clean finish is one run, not reliability. If done cannot be stated in advance, skip the run; unstated done means the run decides. No documented per-run budget cap was found, so the bound is procedural: done-state written before, spending checked at the start and before continuing, and a stop when steering stops working.

The bound matters at Astra prices. [OpenAI's GPT-6.3 Astra model page](https://developers.openai.com/api/docs/models/gpt-6.3-astra) lists $8 input, $0.40 cached, and $40 output per 1M tokens at Standard rates. Past 272,000 input tokens the whole request reprices at $16, $0.80, and $60. For supported providers and gateways, `/status` shows monthly spending and warns at 70% and 85% of the spending limit; unsupported providers get no such warning. OpenAI's launch post says Astra was more likely than 6.2 to continue past warnings in some evaluations, mainly in lower-severity behaviours [vendor claim]. Correction: `codex exec --cloud` is not new in this release.

**Verdict: try, 2. Codex Persistent mode** · Effort: 1 hour, plus token cost · Evidence: primary changelog

## Permission defaults decide the watch list

3. [cospan](https://github.com/keli-wen/cospan) dispatches between Antigravity, Codex, Claude Code, DeepSeek Harness, and Grok Build via official CLIs, with no new keys or proxy. Zero-dependency, MIT, Node.js 20.6+ (checked 17 Dec); connected CLIs must be installed and signed in. Reliability is untested and vendor-terms risk is secondary-reported. Promote after a doctor-check and one bounded review hold up.
**Verdict: watch, 3. cospan cross-vendor handoff** · Effort: 15 min · Evidence: repo

4. [Orca](https://orca.dev/docs/agents/supported) pre-fills each supported agent's permission-bypass flag for new launches, including `--dangerously-skip-permissions` for Claude. Set Settings > Agents > Agent Permissions to Manual before first launch; customized agents and existing chats keep their own mode. Promote when Manual is the fresh-launch default.
**Verdict: watch, 4. Orca** · Effort: half-day · Evidence: repo

5. [Omnigent v0.26.0](https://omnigent.ai/releases/0.26.0) defaults Genie to full access with no approval prompts unless a sandbox policy says otherwise; admins can require approval. Promote when approval prompts are the default and admin policy is the override.
**Verdict: watch, 5. Omnigent v0.26.0** · Effort: 1 hour · Evidence: repo

6. [Claude Code cross-session messaging](https://code.claude.com/docs/en/cross-session-messaging) is neither new nor an orchestrator. It needs v2.1.224+ on macOS, Linux, or WSL2 and v2.1.234+ on native Windows, with availability also depending on provider and configuration. Sessions are discovered and messaged as text; the reel's 1-to-5 control pattern is a [social claim, unverified]. Promote when shown working against the docs.
**Verdict: watch, 6. Claude Code cross-session messaging** · Effort: 5 min · Evidence: primary docs

| Pick | Verdict | Effort | Evidence | Promotion trigger |
|---|---|---|---|---|
| 7. [SSH sessions in Claude Desktop](https://claude.com/changelog/ssh-sessions-in-claude-desktop-are-generally-available) | watch | 15 min | primary changelog | Generally available 15 December on Pro, Max, Ultra, Team, and Enterprise for a trusted Linux, macOS, or Windows machine. Promote when sessions live there. |
| 8. [Voice conversations beta](https://claude.com/changelog/voice-conversations-in-claude-code) | watch | 5 min | primary changelog | Sample on web or desktop; do not rebuild around it. Terminal arrival promotes it. |

**Warning, not a pick:** [MCP event subscriptions](https://code.claude.com/docs/en/mcp) let a server wake Claude during an absence. Public beta, v2.1.345+, Pro, Max, or Ultra, local interactive terminal, Code Mode off, no LLM gateway, feature-flag fetching on, an auto-mode-capable model, and an HTTP or stdio server added on protocol 2026-07-28; claude.ai connectors do not work yet. Event text can carry prompt injection, and Claude acts on it with current permissions, so trusted servers only. Subscribing is blocked in some permission modes, `bypassPermissions` and `dontAsk` among them. Events need an opt-in variable set at launch, and a subscription made with Remote Control on ends after 30 minutes at most.

## Passed on, each for a stated reason

- [Ruflo multi-agent hype reels, @rickcodelab](https://www.instagram.com/reel/DhAokdxIApL/): promotional, no testable delta.
- [ECC roundup, RPA Bots World](https://rpabotsworld.com/top-trending-open-source-agentic-ai-repos-december-2026/): listicle repost, nothing to install or test.
- [Claude Code best-practice reels, @kem_glitch](https://www.instagram.com/reel/Dg5J76ytJ6S/): opinion, no new capability.
- [Claude Code 2.1.350 patch](https://www.claudeupdates.dev/version/2.1.350): bug fixes only; update and move on.
- [Codex 0.179/0.180 alphas](https://briefpanel.com/radar/ai-coding-tools-changelog): pre-releases without notes; stable remains 0.178.0.
- [furkanyesildag/headagent](https://github.com/furkanyesildag/headagent): tiny, unpinned install fallback, below the trust bar.
- [alamops/agetor](https://github.com/alamops/agetor): Orca-shaped, no new release delta.

**Method and evidence**

Checked 14-17 December, primary docs and repos first. Verdicts rest on primary sources; neither try has an independent check here, and plan gates exclude some tiers. A documented Persistent budget cap or `/eval-builder` leaving beta would change the ranking.

With the gate available, run `/eval-builder` against one debated `REVIEW.md` change and keep it only if the eval says it helps. Without the gate, run the permission check at picks 4-5 instead.
