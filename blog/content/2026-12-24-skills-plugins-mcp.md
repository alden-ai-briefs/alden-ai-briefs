---
title: Wake lets agents search their own past sessions
date: 2026-12-24
lane: skills-plugins-mcp
dek: Wake indexes local agent history read-only; mcpfs and claude-mem point the same way, with sharper edges.
description: A tested local session-search MCP to try, plus two memory-shaped watches and the skips behind them.
author: Nasif Rahman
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

I checked 7 items across Dec 23-24; one is worth trying, and I ran that one in a sandbox before writing this.

**In short**
- Wake turns scattered local session files into searchable, read-only MCP tools.
- My sandbox run indexed a synthetic session and found it again; real-history quality is still unproven.
- Two watches, mcpfs and claude-mem, are interesting but not installs for today.

Your agents already wrote the decision down. It is sitting in a JSONL file you will never grep at the right moment.

## 1. Wake is the first session memory I would actually install

[Wake](https://github.com/iAmCorey/Wake) 0.11.4 exposes five read-only MCP tools over your local session history. Released Dec 24, it indexes Claude Code, Codex, Cursor, Gemini CLI and more: search, list sessions, read a transcript, list projects, list memory files. I checked the executed code and its tool output in the sandbox run below, not just its descriptions. A Claude Code and Codex plugin adds a session-start hook so a new session begins knowing where the last one stopped. Inspect the plugin and hook before enabling either; the hook is the part that runs without asking.

I tested the Linux build in a sandbox with a fake home directory and one synthetic Claude Code session. `wake-cli index` indexed it, `wake-cli search zebra` returned both messages with references, and a nonsense term returned no match. The MCP server answered initialize and tools/list with read-only annotations. That is n=1 on synthetic data, worked once; it proves the plumbing, not that search stays sharp across months of real transcripts.

The countercase is platform and freshness. Wake is macOS first, with Linux and Windows labelled experimental, and the index only stays current while the app runs or after a manual refresh. Read-only also is not the same as private: once your agent reads a transcript through Wake, that text can travel to the agent's model provider like any other context. I would still install it before another memory plugin, because it reads history you already have instead of asking you to maintain a second one.

**Verdict: try first, Wake** · Effort: 15 min (estimate) · Evidence: repo

## Memory is getting a second surface

2. [openai/mcpfs](https://github.com/openai/mcpfs) mounts MCP servers as a read-only filesystem: tools become shell scripts, resources and skills become files, and skill digests are checked when opened. That is the right shape for catalogs too big to load up front. OpenAI's own README calls it a developer demo, not production ready, for trusted servers only; it needs a Linux source build, cancels calls after five seconds, and mounted tools run with the mounting process's credentials. Promote when release binaries or a production-ready statement land.
**Verdict: watch, openai/mcpfs** · Effort: 1 hour (estimate) · Evidence: repo

3. [claude-mem v17.20.1](https://github.com/thedotmack/claude-mem/releases/tag/v17.20.1) adds top-of-mind standing rules checked on every prompt, plus guidance to search memory before code or web. The per-prompt check fails open and can be disabled, which is the correct default. What the release notes do not state is the check's cost or false-match rate, and I still do not know whether you run claude-mem at all. Promote when that is confirmed and false matches are counted on ordinary prompts.
**Verdict: watch, claude-mem** · Effort: 15 min (estimate) · Evidence: primary docs/changelog

## The cost is another index to trust

Wake, mcpfs and claude-mem all bet that agents fail from missing context more than from bad context. Today's batch supports the direction, not the dose: a stale index, a wrong transcript or a standing rule matched to the wrong prompt all look like memory while quietly steering the session. Start read-only, keep the refresh visible, and count wrong retrievals before letting any of this write.

## Skipped, and why

[PostHog TasteLab](https://github.com/PostHog/tastelab) (UI calibration belongs with design picks, and no root licence was detected); [Probably plugin](https://docs.probably.co/plugin) (marketing workflows and a spend-capable remote server); [WebLatexMCP](https://github.com/elias-ramzi/WebLatexMCP) (Overleaf paper workflow with no matching need shown); [DEV.HARIS1 100 things to install](https://www.instagram.com/p/DhScV5vDLpL/) (a listicle, no single new installable).

Install Wake, search for one decision you remember making last week, and check the transcript it returns is the right one.
