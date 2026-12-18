---
title: Claude Code can now test its own review rules
date: 2026-12-17
lane: claude-code-agents
dek: "/eval-builder scores a REVIEW.md change against your past PRs; without enough real history, the grade means little."
description: "Two gated tries, neither tested here: grade review rules on your own PR history, and bound a long run before it spends."
author: Nasif Rahman
slug: claude-code-test-its-own-review-rules
tags: [claude-code, codex, coding-agents]
try: 2
watch: 6
skip: 7
---

Claude Code & Coding Agents · 17 December 2026

# Claude Code can now test its own review rules

**In short**
- `/eval-builder` grades a `REVIEW.md` change on your past PRs: bugs caught against comments on healthy PRs. Paid, telemetry on, real PR history (docs' 20-bug-PR line), or the score is luck.
- Codex Persistent earns a try only on a steerable long job: it can run for hours, OpenAI says, no per-run budget cap found; spending check first.
- cospan hands one bounded review to a second vendor's CLI, on watch until reliability is shown; fleet orchestrators stay there over permission defaults.

I checked 15 releases/repos/posts, 14-17 December, primary first, testing neither try, so no independent check of either is in this batch. `/eval-builder` needs a paid subscription with telemetry on (Claude Code is not installed here); Persistent needs an eligible-plan sign-in plus a usage budget. Verdicts rest on primary docs/repo; tries are ranked, efforts are estimates. Lack either gate and bookmarking changes nothing: check the permission defaults at picks 4-5 instead, and revisit the tries only when a gate lifts.

## Review rules you can measure beat review rules you argue about

Start with `/eval-builder`, not another prompt tweak. [`/eval-builder` in the Claude Code changelog](https://code.claude.com/docs/en/changelog) arrived in 2.1.347 on 14 December as a beta for subscribers, testing `/code-review` rules against historical PRs to see if a `REVIEW.md` change helps. The same day's changelog added a prompt, shown when Claude stops without an auto-mode-blocked action, to allow it (`ctrl+x o` once, `ctrl+x y` always, for a terminal command); two days later auto mode, connected to Anthropic directly, also began asking about a command it blocked inside a subagent once the subagent finishes.

It turns taste into a before/after number only with PR history worth replaying; without that, wait. The [eval-builder docs](https://code.claude.com/docs/en/eval-builder) score Recall over your known bugs, not PRs (a PR can carry several, and a bug counts as caught only when more than half of its three default reviews rate it important) and Noise as average comments per healthy PR, nits included. Both slices are your history: a better score can mean overfitting old PRs, not catching new bugs; three PRs cannot separate rule from luck. The docs' starting line is at least 20 bug-introducing PRs (plus as many healthy ones), with about a third held back as a final check; your own eval variance tests it. Subscription only — API keys aren't supported, so remove `ANTHROPIC_API_KEY` first — telemetry must stay on, it needs v2.1.346 or later, a full clone, and a session model other than Claude Opus 5 (HIPAA orgs are excluded; native Windows needs Git Bash), and each run's shown cost limit can be exceeded. I will revisit by 14 January 2027, or sooner if it leaves beta.

**Verdict: try, 1. Claude Code /eval-builder (untested by me)** · Effort: 1 hour (estimate, plus usage; the docs' 20-bug-PR starting line) · Evidence: primary changelog

## Longer runs make the permission plumbing the product

Give Codex Persistent mode one bounded, steerable job first, bound before it starts. [Codex 0.178.0 in OpenAI's changelog](https://learn.chatgpt.com/docs/changelog) (15 December) defaults eligible new chats with no model configured to GPT-6.3 Astra and adds Persistent mode in supported chats: `/goal` on its own, then your task, `/persistent` to toggle, Tab to steer mid-turn, even while it sleeps. OpenAI's launch post says Persistent work can run for hours, sometimes more than a day, and its API guide (beta) warns it can increase token usage and cost [vendor claim, verified as stated]. Hours are a duration claim, not a reliability result: nothing here shows how often a run ends where you wanted.

That adoption case is narrow: a long job you can steer, not babysit, ending in a state you can review. Make the first run concrete: pick one avoided refactor, write what done looks like before `/goal`, check spending first, steer with Tab if it drifts, and review the end state rather than the hours it ran; one clean finish is one run, not reliability. If you cannot state done in advance, skip it for now; unstated done means the run decides. A documented per-run budget cap would widen the case; none was found, so the bound you actually have is procedural: done-state written before, spending checked at the start and before continuing, and a stop when steering stops working.

Why that bound matters: [OpenAI's GPT-6.3 Astra model page](https://developers.openai.com/api/docs/models/gpt-6.3-astra) lists $8 input / $0.40 cached / $40 output per 1M tokens (Standard); past 272,000 input tokens the whole request reprices at $16/$0.80/$60. For supported providers and gateways, `/status` shows monthly spending and warns at 70% and 85% of your spending limit, so check it before the run and before letting one continue — if your provider is unsupported, you have no such warning. OpenAI's launch post says in some evaluations Astra was more likely than 6.2 to continue past warnings, primarily in lower-severity behaviors [vendor claim]. Correction: `codex exec --cloud` is not new in this release, whatever the roundups said.

**Verdict: try, 2. Codex Persistent mode (untested by me)** · Effort: 1 hour (estimate, plus token cost; eligible plan and sign-in first) · Evidence: primary changelog

## A small handoff tool beats a fleet you have to babysit

[cospan](https://github.com/keli-wen/cospan) dispatches between five harnesses via official CLIs, no new keys or proxy. The five: Antigravity, Codex, Claude Code, DeepSeek Harness, Grok Build; zero-dependency, MIT, Node.js 20.6+ (checked 17 Dec), and whichever of those CLIs you connect installed and signed in. It pays only once you already run two of them; reliability is untested, vendor-terms risk secondary-reported. Doctor-check, then one bounded review.

**Verdict: watch, 3. cospan cross-vendor handoff** · Effort: 15 min (estimate) · Evidence: repo

## Watching the permission defaults, not the demos

The defaults below matter only if one is already in your setup.

**4. [Orca](https://orca.dev/docs/agents/supported)**: each supported agent's permission-bypass flag is pre-filled for new launches (`--dangerously-skip-permissions` for Claude). Set Settings > Agents > Agent Permissions to Manual before first launch; customized agents and existing chats keep their own mode. Manual as the fresh-launch default promotes it.
**Verdict: watch, 4. Orca** · Effort: half-day (estimate) · Evidence: repo

**5. [Omnigent v0.26.0](https://omnigent.ai/releases/0.26.0)**: Genie defaults to full access, no approval prompts, unless a sandbox policy says otherwise; admins can require approval. Approval prompts by default, admin policy as override, would promote it.
**Verdict: watch, 5. Omnigent v0.26.0** · Effort: 1 hour (estimate) · Evidence: repo

**6. [Claude Code cross-session messaging](https://code.claude.com/docs/en/cross-session-messaging)** is neither new nor an orchestrator: requires v2.1.224+ on macOS/Linux/WSL2 (v2.1.234+ native Windows), with availability also depending on provider and configuration; sessions are discovered and messaged as text. Do not build on the reel's unverified 1-to-5 control pattern [social claim, unverified]. Promote when it is shown working against the docs.
**Verdict: watch, 6. Claude Code cross-session messaging** · Effort: 5 min (estimate) · Evidence: primary docs; reel pattern unverified

| Pick | Verdict | Effort | Evidence | Why watch / promotion trigger |
|---|---|---|---|---|
| 7. [SSH sessions in Claude Desktop](https://claude.com/changelog/ssh-sessions-in-claude-desktop-are-generally-available) | watch | 15 min (estimate) | primary changelog | Generally available 15 December on Pro/Max/Ultra/Team/Enterprise, for a trusted remote machine (Linux, macOS, or Windows). Promote when your sessions live there. |
| 8. [Voice conversations beta](https://claude.com/changelog/voice-conversations-in-claude-code) | watch | 5 min (estimate) | primary changelog | Sample on web or desktop; do not rebuild around it. Terminal arrival promotes it. |

**Not a pick, a warning**: [MCP event subscriptions](https://code.claude.com/docs/en/mcp) let a server wake Claude while you are away (public beta, v2.1.345+, Pro/Max/Ultra, local interactive terminal, Code Mode off, no LLM gateway, feature-flag fetching on, auto-mode-capable model, and an HTTP/stdio server you added on protocol 2026-07-28; claude.ai connectors don't work yet). Event text can carry prompt injection and Claude acts on it with your current permissions: trusted servers only — subscribing is blocked in some permission modes, `bypassPermissions`/`dontAsk` among them, events need an opt-in variable set at launch, and a subscription made with Remote Control on ends after 30 minutes at most.

## Less supervision is the whole bill

Every pick trades supervision for reach: Persistent runs drift and spend, evals overfit, handoffs add failure modes. Plan gates bite too: MCP events and voice exclude some tiers, Codex-default eligibility depends on your account. Keep each first run small, bounded, reviewed like a junior's PR.

## Passed on, each for a stated reason

- [Ruflo multi-agent hype reels, @rickcodelab](https://www.instagram.com/reel/DhAokdxIApL/) (promotional, no try-able delta)
- [ECC / Everything Claude Code roundup, RPA Bots World](https://rpabotsworld.com/top-trending-open-source-agentic-ai-repos-december-2026/) (listicle repost, nothing to install or test)
- [Claude Code best-practice / worse-list reels, @kem_glitch](https://www.instagram.com/reel/Dg5J76ytJ6S/) (opinion, no new capability)
- [Claude Code 2.1.350 patch](https://www.claudeupdates.dev/version/2.1.350) (bug fixes only, no named delta; just update)
- [Codex 0.179/0.180 alphas](https://briefpanel.com/radar/ai-coding-tools-changelog) (pre-releases with no notes; stable remains 0.178.0)
- [furkanyesildag/headagent](https://github.com/furkanyesildag/headagent) (tiny, unpinned install fallback; fails the trust bar cospan clears)
- [alamops/agetor](https://github.com/alamops/agetor) (Orca-shaped, no new release delta)

cospan, SSH sessions in Claude Desktop, and voice conversations beta are watches, not tries: unproven reliability, and neither other pick changes this week's work.

Do this first, if you have the gate (the test I could not run): run `/eval-builder` against one `REVIEW.md` change you have been debating, and keep it only if the eval says it helps. Without the gate, do picks 4-5's permission check instead.

