---
title: Build the MCP server after choosing its shape
date: 2026-12-23
lane: skills-plugins-mcp
dek: Anthropic's mcp-server-dev plugin asks deployment questions before scaffolding, while GitHub MCP 2.4.2 trims security-alert noise for existing users.
description: Install Anthropic's official MCP build skills, upgrade GitHub MCP if you run it, and watch secret redaction, local document retrieval and discovery testing.
author: Nasif Rahman
slug: mcp-server-shape-first
tags: [mcp, agent-skills, plugins, security]
scale: normal
window: 2026-12-22/2026-12-23
skill_version: 2.23.0
try: 2
watch: 3
skip: 5
---

# Build the MCP server after choosing its shape

I checked 11 items across Dec 22-23; two are worth trying, untested by me.

**In short**
- [mcp-server-dev](https://github.com/anthropics/claude-plugins-official/tree/main/plugins/mcp-server-dev) is Anthropic's official plugin for designing an MCP server before writing one.
- It routes you to remote HTTP, an MCPB bundle, local stdio or an in-chat app, based on who uses it and what it touches.
- [GitHub MCP Server 2.4.2](https://github.com/github/github-mcp-server/releases/tag/v2.4.2) is an upgrade for current users, mainly for blame and leaner security alerts.

Plenty of MCP servers start as a local script. The deployment model shows up later, usually in public.

## Deployment first, scaffolding second

1. [mcp-server-dev](https://github.com/anthropics/claude-plugins-official/tree/main/plugins/mcp-server-dev) interrogates the use case before it scaffolds anything. The entry skill, `build-mcp-server`, asks what you are connecting to, who will use it, how large the action surface is and whether you need in-chat UI. From that it recommends remote streamable-HTTP for cloud APIs, an MCPB bundle for servers that must touch the local machine, a local stdio prototype, or hands off to `build-mcp-app` for interactive widgets and `build-mcpb` for packaging. Reference files cover auth flows, tool-description writing, widget templates, manifest schemas and security hardening. I read the skill descriptions your agent would load before anything executes; read them yourself before enabling, because a skill is instructions with your agent's permissions.

The countercase is timing. If you are not building an MCP server this month, this is three more skill descriptions in every session for a job you may not do. Install it when a server is actually on your list, then start with `/mcp-server-dev:build-mcp-server` and see whether its questions catch a deployment mistake you would have made. Judge it on that, not on whether the scaffold compiles.

**Verdict: try first, mcp-server-dev** · Effort: 5 min (estimate) · Evidence: repo

## Quieter alerts, same server

2. [GitHub MCP Server 2.4.2](https://github.com/github/github-mcp-server/releases/tag/v2.4.2) makes `get_file_blame` available without Insiders mode. It also lets you choose which fields Dependabot, code scanning and secret scanning alerts return, so triage stops paying for fields nobody reads. Smaller additions: `get_commit` now signals when more changed files exist, raw patches are opt-in, and tool-call logging can run without arguments or response content. I checked the registration metadata, the tool descriptions loaded before execution. An experimental file-downloads extension covers public GitHub.com files in supported agents; treat that word experimental literally.

This only earns its slot if the server is already in your config. Yesterday's auto-merge warning still stands, and nothing here changes it. Upgrade for blame and alert field selection, choose the smallest field set that still lets you triage, and leave downloads off until you need a public file badly enough to test them.

**Verdict: try second, GitHub MCP Server 2.4.2** · Effort: 5 min (estimate) · Evidence: primary docs/changelog

## Three watches, each with a trigger

3. [claude-mem v17.19.0](https://github.com/thedotmack/claude-mem/releases/tag/v17.19.0) redacts recognized secrets before notes and logs are written. It also omits output from commands that print a bare credential. The release notes do not state what share of secrets the patterns catch, so this is a floor, not a guarantee. Promote when we know you run claude-mem and a fake key survives the test by being removed.
**Verdict: watch, claude-mem v17.19.0** · Effort: 5 min (estimate) · Evidence: primary docs/changelog

4. [pdfctx](https://github.com/StanislavV01/pdfctx) is a local MCP server for PDF, Word, PowerPoint and HTML retrieval, with page and bounding box on every block. Its author reports strong FinanceBench results, maintainer-run and not reproduced here, on filings that may look nothing like your documents. Promote after a sandbox run on your own files where wrong answers and bad citations are counted.
**Verdict: watch, pdfctx** · Effort: 15 min (estimate) · Evidence: repo

5. [get-mcp-found](https://github.com/ChrisWu132/get-mcp-found) tests what agents actually search for and pick before you rewrite your MCP server's name and listings. It is a day old, and its own results are two agents with one run each, counting steps rather than repeat picks. Promote when you publish a server, or when someone runs the trial repeatedly.
**Verdict: watch, get-mcp-found** · Effort: 15 min (estimate) · Evidence: repo

## The shape question is the cheap one

Today's useful picks both remove a decision you would otherwise make badly by default: where a server runs, and which alert fields flood your context. Neither needs a new account or a new habit. I'd install mcp-server-dev only with a server in mind, upgrade GitHub MCP only if it is already running, and let the watches earn their way in with a test each.

## Skipped, and why

[sharp-search](https://github.com/Belluxx/sharp-search) (author benchmark on bot-protected pages, answer quality unmeasured); [anomalyco/browse](https://github.com/anomalyco/browse) (agents in your real logged-in browser is a broad surface without a named need); [mirabase](https://github.com/mirabase/mirabase) (another cross-agent context system, author token claims); [vercel-labs/skills v1.12.2](https://github.com/vercel-labs/skills/releases/tag/v1.12.2) (copy-mode and parser fixes only); [Aarish Khan's install infographic](https://www.facebook.com/Aariiishkhan/posts/pfbid031C9zYfHet6B1ZM4LHvUUzipH4iFuaDSRdohgsLk1pEonzVu2wpQE7MpK1tstCywel) and [Saad Toor's 50-item carousel](https://www.facebook.com/saadtoorx/posts/pfbid02Jncjp5i8g97QhxKtuEsyBq1Axxiskg5dNXRMk23rB27RYZ91CbALYzAYmRu3hsQzl) (listicles, no single new installable).

Install mcp-server-dev the day you next sketch an MCP server, and answer its deployment questions before you write the first tool.
