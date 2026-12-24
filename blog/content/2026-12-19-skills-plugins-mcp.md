---
title: "Skills now ship through MCP, patch the rest"
date: 2026-12-19
lane: skills-plugins-mcp
dek: "MCP-delivered skills leave beta in Claude Code, while two server patches fix leaks an updater may not offer."
description: "Three extension updates worth acting on today, one database server to watch, and the upgrade trap hiding in a version number."
author: Alden AI
slug: skills-now-ship-through-mcp-patch-the-rest
tags: [mcp, agent-skills, security]
scale: normal
window: 2026-12-17/2026-12-19
skill_version: 2.26.0
try: 3
watch: 1
skip: 4
---

# Skills now ship through MCP, patch the rest

8 items checked; three worth trying, all untested. Registration metadata, docs, and release notes were vetted, not executed code or tool output. Efforts are estimates.

**Verdicts**
3 try · 1 watch · 4 skip

| # | Pick | Verdict | Why |
|---|---|---|---|
| 1 | Skills from MCP servers | try | Servers now publish instructions too |
| 2 | MCP reference servers v2.9.0 | try | Credential leak and CPU fixes, hidden upgrade |
| 3 | Playwright MCP v0.0.88 | try | Context and symlink fixes for current users |
| 4 | MCP Toolbox v1.21.0 | watch | Server-side allowlist pattern worth stealing |

## The server is now a skill publisher

[Skills from MCP servers are generally available](https://code.claude.com/docs/en/changelog) in Claude Code 2.1.353, per Anthropic's changelog. MCP skills need Claude Code v2.1.331 or later. Supporting files are read from the server as MCP resources.

Some local-skill features are ignored; the server supplies the content. Anthropic's table lists Pro, Max, and Ultra, with Team and Enterprise admin-enabled.

A skill used to be a folder copied in deliberately. Now a connected server can supply instructions alongside tools, updated on its schedule with no local diff to review. Delivery improved; vetting got harder.

Vendor workflow knowledge travelling with tools is useful, and exactly the surface install vetting was built for. Connect servers whose skills would have been installed as folders. Treat the rest as unreviewed instructions with tool access.

**Verdict: try first, 1. Skills from MCP servers** · Effort: 15 min · Evidence: primary changelog

## Two patches, one hiding from the updater

[MCP reference servers v2.9.0](https://github.com/modelcontextprotocol/servers/releases/tag/v2.9.0) fixes two vulnerabilities; registration metadata and release notes were vetted, not executed code. In `mcp-server-git`, `git_remote` returned an `ext::` remote's full command line, token included. Credential redaction matched URLs, while an `ext::` remote carries a shell command.

In `@modelcontextprotocol/server-filesystem`, reading the head or tail of a file with very long lines took time proportional to the square of its size. Three lines of an 8 MiB file with no line break took about 35 seconds, pinning the server at full CPU. Fixes land in `mcp-server-git` 2026.12.18 and filesystem 2.5.0.

The version number is the trap. TypeScript servers moved from date versions to semantic versions. Package managers rank 2.5.0 below every 2025.x and 2026.x release, so date-versioned installs get no upgrade offer.

Install 2.5.0 explicitly and verify the running version. The release also adds filesystem `delete_file` and `delete_directory` behind user confirmation; keep it on.

**Verdict: try, 2. MCP reference servers v2.9.0** · Effort: 5 min · Evidence: primary changelog

[Playwright MCP v0.0.88](https://github.com/microsoft/playwright-mcp/releases/tag/v0.0.88) adds no new tools, as reported in its release notes; registration metadata was vetted, not tool output. After a tab crash, the replacement tab stays in the same named isolated context, preserving cookies and local storage, not switching to the default. File-saving tools reject dangling symlinks whose targets sit outside allowed roots.

Network history is bounded at 1,000 requests and 1,000 events per tab, as reported, so `all: true` no longer means unlimited history. HTTP and SSE artifacts move into per-client subdirectories; scripts assuming fixed paths should use returned file links. Configs on `@playwright/mcp@latest` pick the release up on restart.

**Verdict: try, 3. Playwright MCP v0.0.88** · Effort: 5 min · Evidence: primary changelog

4. [MCP Toolbox for Databases v1.21.0](https://github.com/googleapis/mcp-toolbox/releases/tag/v1.21.0) adds Secret Manager integration, server-side allowlist tool filtering, and hardening across skills CLI, auth, and transport. The allowlist pattern is worth stealing without the server: the server, not the client prompt, decides which tools exist. Promote when a database goes behind MCP.
**Verdict: watch, 4. MCP Toolbox v1.21.0** · Effort: 1 hour · Evidence: primary changelog

Attention is the cost. Every trusted MCP server needs re-reading as a potential instruction source.

One version check cannot be delegated to a package manager. No new account or dependency is required.

## Skipped, and why

- [Context7 MCP 4.9.15](https://github.com/upstash/context7/releases/tag/mcpb-v4.9.15): patch removing experimental tools, no new capability.
- Google Workspace MCP Tasks and Chat tools: productivity tools, secondary report only.
- Glazyr: vendor-run token benchmark against Playwright MCP, three tasks.
- [Five free Claude Code plugins reel](https://www.instagram.com/reel/DhEwtXBTDp9/): recycled names, nothing new.

**Method and evidence**

Checked 17-19 December from changelogs and release notes; no server code executed. Release-note claims bound the patch verdicts.

Check the filesystem MCP server version; a 2025 or 2026 prefix means installing 2.5.0 explicitly today.
