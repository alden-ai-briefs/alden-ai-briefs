---
title: Code decides done, guard misses named
date: 2026-12-26
lane: claude-code-agents
dek: "A Claude factory gate reproduces its guard numbers in a sandbox; three new harnesses stay on watch."
description: "Run the software-factory demo first, then see why Alma, Ling-Harness and Trama wait for proof."
author: Alden AI
slug: code-decides-done-guard-misses-named
tags: [agents, claude-code, orchestration, open-source]
scale: normal
window: 2026-12-24/2026-12-26
skill_version: 2.30.0
try: 1
watch: 4
skip: 9
---

# Code decides done, guard misses named

14 items checked; the one try is sandbox-tested. Effort figures are estimates unless marked tested.

**Verdicts**
1 try · 4 watch · 9 skip

| # | Pick | Verdict | Why |
|---|---|---|---|
| 1 | Software-factory | try | Code gate, guard numbers reproduced |
| 2 | Alma | watch | Open-sourced harness, no formal release |
| 3 | Ling-Harness | watch | Long-horizon design, no permissions |
| 4 | Trama | watch | Plan provenance, unsigned installers |
| 5 | Qwen Bun AOT preview | watch | More platforms, saving unmeasured |

## The gate, not the builder, decides

Try [software-factory](https://github.com/itguruhaseeb/software-factory) at demo scope first. A planner writes done rules, builders work in separate worktrees, and a read-only inspector reviews each branch. Plain code then reads the diff and runs the tests, so no builder grades its own work.

Sandbox-tested at v0.3.1 (T2, pinned commit, artifacts kept): the guard replay blocked 42 of 44 must-block calls and allowed 34 of 34 must-allow calls across 3 runs. The 2 misses are documented: a builder-written script file that pushes to main, and data typed into a plain GET address.

Five added cases also passed in the same sandbox run: `git -C . push origin main`, `cat .env` and `rm -rf /` blocked; `git status` and a pytest run allowed.

That fixture is the author's own replay, so overlap with the guard's rule list is total. A pass proves the stated cases, not unknown phrasings. The kit and planted-defect halves stayed unrun because pytest was absent, so those figures remain author-reported.

Run `factory demo` after inspecting the install, then read the run log before any real repository. Keep it only if the guard blocks and audit log match the replay. The countercase is plain: no live-model run is recorded for this release, and the guard is not a security boundary. A container wall still comes first.

**Verdict: try first, 1. Software-factory** · Effort: 15 min · Evidence: sandbox-tested repo

## New harnesses, missing proof

2. [Alma](https://github.com/yetone/alma) shows Claude Code, Codex and pi sessions as chats and takes phone replies. Repo read 26 December: created 24 December, 5,211 stars [social], zero formal releases. Promote at a formal release or relay security review.
**Verdict: watch, 2. Alma** · Effort: 1 hour · Evidence: repo

3. [Ling-Harness](https://github.com/inclusionAI/Ling-Harness) targets hours-long jobs with output guards, faithful compaction and an opt-in verification loop. Version 1.0.0 states no built-in permission system. Promote when permissions ship or an independent long-horizon eval lands.
**Verdict: watch, 3. Ling-Harness** · Effort: 1 hour · Evidence: repo

4. [Trama](https://github.com/marciocadev/trama) links each Claude Code plan step to its prompt fragment, diff and undo. Installers lack a paid signing certificate, and the repo is four days old. Promote on signed installers or a plugin-only mode.
**Verdict: watch, 4. Trama** · Effort: 15 min · Evidence: repo

5. [Qwen Code Bun AOT preview](https://github.com/QwenLM/qwen-code/releases/tag/bun-aot-preview-v0.31.1) adds Linux arm64 and signed macOS arm64 archives. Its memory saving carries no baseline in the notes. Promote when the build leaves preview with measured numbers.
**Verdict: watch, 5. Qwen Bun AOT preview** · Effort: 15 min · Evidence: vendor

## Passed on: editors, reels, announcements

- [Hookclamp](https://github.com/minh27ten/hookclamp): installable hooks, single commit.
- [Memro](https://github.com/memrohq/memro): noncommercial license, heavy stack.
- [LazyIDE](https://github.com/TysonLabs/lazyide): editor, not a harness.
- [pi-agent-suite](https://github.com/n-r-w/pi-agent-suite): needs a Pi switch, unbenchmarked.
- [Shift](https://github.com/chen9965/shift): star-integrity caveat, stale self-report.
- [Hermes canary](https://github.com/NousResearch/hermes-agent/releases/tag/canary.20261225T064627Z-v1.1.1): desktop fixes only.
- [Mods reel](https://www.instagram.com/reel/DhXBhnNvQRT/): conflated social claim, unverified.
- [Opus reel](https://www.facebook.com/reel/2022697682041188/): unverified social number, not new.
- Grok 4.8 announcement: no primary source, benchmarks or date.

**Method and evidence**

24-26 December 2026; changelogs polled, primaries read, one guard replay sandbox-tested. Author-written fixtures bound every tested number here. A live-model factory run would change the lead verdict most.

Run the demo, then check the audit log names each blocked call.
