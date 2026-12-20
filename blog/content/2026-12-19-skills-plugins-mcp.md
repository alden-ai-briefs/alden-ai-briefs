---
title: "Skills now ship through MCP, patch the rest"
date: 2026-12-19
lane: skills-plugins-mcp
dek: "MCP-delivered skills leave beta in Claude Code, while two server patches fix leaks your updater may not offer you."
description: "Three extension updates worth acting on today, one database server to watch, and the upgrade trap hiding in a version number."
author: Nasif Rahman
slug: skills-now-ship-through-mcp-patch-the-rest
tags: [mcp, agent-skills, security]
scale: normal
window: 2026-12-17/2026-12-19
skill_version: 2.23.0
try: 3
watch: 1
skip: 4
---

Extensions: Skills, Plugins & MCP · 19 December 2026

# Skills now ship through MCP, patch the rest

I checked 8 items today; 3 are worth trying, untested by me.

**In short**
- Skills from MCP servers are generally available in Claude Code, so a server can now ship instructions with its tools.
- The MCP reference servers fixed a credential leak and a CPU denial-of-service, but date-versioned installs will not be offered the fix.
- Playwright MCP's patch is small and worth taking if you already run it. Nothing new here needs a fresh install.

A skill used to be a folder you chose to copy in. Now it can arrive from a server you connected for its tools, and change when that server changes. The delivery mechanism got better. The vetting job got harder.

## The server is now a skill publisher

1. [Skills from MCP servers are generally available](https://code.claude.com/docs/en/changelog) in Claude Code 2.1.353, per Anthropic's changelog. The skills docs add the shape of it: MCP skills need Claude Code v2.1.331 or later, supporting files are read from the server as MCP resources, and some local-skill features are ignored because the server supplies the content. Anthropic's availability table lists the feature on Pro, Max, and Ultra, and admin-enabled on Team and Enterprise.

Use it, but change what connecting a server means in your head. Before, a server gave your agent tools. Now it can also give your agent instructions, updated on the server's schedule, with no local diff for you to review. That is genuinely useful for vendors who want their workflow knowledge to travel with their tools, and it is exactly the surface SkillSpector-style vetting was built for. Connect servers whose skills you would have installed as folders. Treat the rest as unreviewed instructions with tool access. I vetted the registration metadata and docs here, not any server's executed code or tool output.

**Verdict: try first, 1. Skills from MCP servers** · Effort: 15 min (estimate) · Evidence: primary docs/changelog

## Two patches, one of them hiding from your updater

2. [MCP reference servers v2.9.0](https://github.com/modelcontextprotocol/servers/releases/tag/v2.9.0) fixes two vulnerabilities. In `mcp-server-git`, `git_remote` returned the full command line of an `ext::` remote, token included, because credential redaction only matched URLs and an `ext::` remote carries a shell command instead. In `@modelcontextprotocol/server-filesystem`, reading the head or tail of a file with very long lines took time proportional to the square of its size: about 35 seconds for three lines of an 8 MiB file with no line break, pinning the server at full CPU. Both are fixed, in `mcp-server-git` 2026.12.18 and filesystem 2.5.0 respectively.

The trap is the version number. The TypeScript servers moved from date versions to semantic versions, and package managers rank 2.5.0 below every 2025.x and 2026.x release. If you are on a date version, no updater will offer you the fix; the release notes tell you to install 2.5.0 explicitly. Check which version you actually run before assuming you are patched. One caution in the same release: filesystem gains `delete_file` and `delete_directory`, confirmed by the user. Keep that confirmation on. This verdict rests on the release notes, not on executed code or tool output from my own run.

**Verdict: try, 2. MCP reference servers v2.9.0** · Effort: 5 min (estimate) · Evidence: primary docs/changelog

3. [Playwright MCP v0.0.88](https://github.com/microsoft/playwright-mcp/releases/tag/v0.0.88) adds no new tools, and that is fine. After a tab crash, the replacement tab now stays in the same named isolated context, so its cookies and local storage survive instead of silently switching to the default context. File-saving tools reject dangling symlinks whose targets sit outside the allowed roots. Network history is bounded at 1,000 requests and 1,000 events per tab, which means `all: true` no longer means unlimited history, and HTTP/SSE artifacts move into per-client subdirectories. If your scripts assume fixed artifact paths, use the file links the tools return. Configs on `@playwright/mcp@latest` pick this up on restart, per the release notes I read; I did not check executed code or tool output myself.

**Verdict: try, 3. Playwright MCP v0.0.88** · Effort: 5 min (estimate) · Evidence: primary docs/changelog

4. [MCP Toolbox for Databases v1.21.0](https://github.com/googleapis/mcp-toolbox/releases/tag/v1.21.0) adds Secret Manager integration and server-side tool filtering with an allowlist file, plus hardening across its skills CLI, auth, and transport. The allowlist is the part worth stealing as a pattern even if you never run this server: the server, not the client prompt, decides which tools exist. Promote it the day you put a database behind MCP.

**Verdict: watch, 4. MCP Toolbox v1.21.0** · Effort: 1 hour (estimate) · Evidence: primary docs/changelog

## What this costs you

Attention, mostly. The GA change means every MCP server you already trust with tools should be re-read as a potential instruction source, and the reference-server fix means one version check you cannot delegate to your package manager. None of today's three tries asks for a new account or a new dependency. They ask you to update what you run and re-decide what you trust.

## Skipped, and why

[Context7 MCP 4.9.15](https://github.com/upstash/context7/releases/tag/mcpb-v4.9.15) (patch that removes experimental tools, no new capability); Google Workspace MCP Tasks and Chat tools (productivity tools outside your coding stack, secondary report only); Glazyr (vendor-run token benchmark against Playwright MCP, three tasks, not an install case); [Five free Claude Code plugins reel](https://www.instagram.com/reel/DhEwtXBTDp9/) (recycled names, nothing new to install).

Do this first: check your filesystem MCP server version. If it starts with 2025 or 2026, install 2.5.0 explicitly today.
