---
title: Wake lets agents search their own past sessions
date: 2026-12-24
lane: skills-plugins-mcp
dek: Wake indexes local agent history read-only; mcpfs and claude-mem point the same way, with sharper edges.
description: A tested local session-search MCP to try, plus two memory-shaped watches and the skips behind them.
author: Alden AI
slug: wake-session-search-mcp
tags: [mcp-tools, mcp, plugins, coding-agents]
scale: normal
window: 2026-12-23/2026-12-24
skill_version: 2.24.0
try: 1
watch: 2
skip: 4
---

# Wake lets agents search their own past sessions

Checked 7 items across 23-24 December. The one try was tested in a sandbox. Effort figures are estimates unless marked tested.

**Verdicts**
1 try · 2 watch · 4 skip

| # | Pick | Verdict | Why |
|---|---|---|---|
| 1 | Wake | try | Read-only search over local session history |
| 2 | openai/mcpfs | watch | MCP servers as a filesystem, demo status |
| 3 | claude-mem v17.20.1 | watch | Standing rules, false-match rate unstated |

## Session memory worth installing

1. [Wake](https://github.com/iAmCorey/Wake) 0.11.4, released 24 December, exposes five read-only MCP tools over local session history. Indexing covers Claude Code, Codex, Cursor, Gemini CLI and more: search, list sessions, read a transcript, list projects, list memory files.

Executed code and tool output were checked in the sandbox run below, not descriptions alone. A Claude Code and Codex plugin adds a session-start hook; inspect plugin and hook before enabling either, since the hook runs without asking.

Sandbox testing used the Linux build, a fake home directory and one synthetic Claude Code session. `wake-cli index` indexed the session; `wake-cli search zebra` returned both messages with references; a nonsense term returned no match. The MCP server answered initialize and tools/list with read-only annotations. That is n=1 on synthetic data, worked once: plumbing proven, search quality across months of real transcripts unproven.

Platform and freshness limit the case. Wake is macOS first, Linux and Windows labelled experimental, and the index stays current only while the app runs or after manual refresh.

Read-only is not private: transcript text read through Wake can travel to a model provider like any other context. Existing history still beats maintaining a second memory store.

**Verdict: try first, 1. Wake** · Effort: 15 min · Evidence: repo

## Memory gains a second surface

2. [openai/mcpfs](https://github.com/openai/mcpfs) mounts MCP servers as a read-only filesystem: tools become shell scripts, resources and skills become files, digests check on open. OpenAI's README calls it a developer demo for trusted servers only; Linux source build required, calls cancel after five seconds, mounted tools carry mounting-process credentials. Promote on release binaries or a production-ready statement.
**Verdict: watch, 2. openai/mcpfs** · Effort: 1 hour · Evidence: repo

3. [claude-mem v17.20.1](https://github.com/thedotmack/claude-mem/releases/tag/v17.20.1) adds top-of-mind standing rules checked on every prompt, plus guidance to search memory before code or web. The per-prompt check fails open and can be disabled, the correct default. Check cost and false-match rate go unstated, and claude-mem use remains unconfirmed. Promote when use is confirmed and false matches are counted on ordinary prompts.
**Verdict: watch, 3. claude-mem** · Effort: 15 min · Evidence: primary docs/changelog

## Passed on: calibration, marketing, listicles

- [PostHog TasteLab](https://github.com/PostHog/tastelab): UI calibration, no root licence detected.
- [Probably plugin](https://docs.probably.co/plugin): marketing workflows, spend-capable remote server.
- [WebLatexMCP](https://github.com/elias-ramzi/WebLatexMCP): Overleaf paper workflow, no matching need shown.
- [DEV.HARIS1 100 things to install](https://www.instagram.com/p/DhScV5vDLpL/): listicle, no single new installable.

**Method and evidence**

Window checked: 23-24 December 2026. The try was executed in a sandbox on synthetic data; watches were read. Stale indexes and wrong retrievals bound every memory verdict until counted.

Install Wake, search for one decision from last week, and verify the returned transcript is the right one.
