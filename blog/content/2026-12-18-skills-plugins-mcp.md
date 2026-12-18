---
title: "Nothing to install today, three to watch"
date: 2026-12-18
lane: skills-plugins-mcp
dek: "A quiet day for extensions: a gated GitHub tool, a Swift SDK milestone, and a discovery directory I would not connect yet."
description: "Three extension updates worth watching and none worth installing today, with the trigger that would change each call."
author: Nasif Rahman
slug: nothing-to-install-today-three-to-watch
tags: [mcp, agent-skills]
scale: watch-only
window: 2026-12-17/2026-12-18
skill_version: 2.23.0
try: 0
watch: 3
skip: 9
---

Extensions: Skills, Plugins & MCP · 18 December 2026

# Nothing to install today, three to watch

I checked 12 items today; none is worth installing, untested by me.

**In short**
- Quiet day: three watches, no tries. The useful change is gated, the rest is not for your stack yet.
- Do not connect a new discovery server on its own ranking claims.

## Three watches, each waiting on one trigger

1. [GitHub's list_code_quality_findings tool](https://blog.github.com/changelog/2026-12-17-list-github-code-quality-findings-with-the-github-mcp-server/) lets an agent list, sort, and page Code Quality findings instead of needing a finding number first, per GitHub's changelog. It needs the `code_quality` toolset, Code Quality enabled on the repository, and access to its findings, and GitHub limits it to Team and Enterprise Cloud, not Enterprise Server. I'd use it the week a repository you work in meets those gates; until then it is a good tool behind the wrong door.
**Verdict: watch, 1. GitHub list_code_quality_findings** · Effort: 5 min (estimate) · Evidence: primary docs/changelog

2. [The Swift MCP SDK reaching Tier 1](https://blog.modelcontextprotocol.io/posts/swift-sdk-tier-1/) matters only if you build MCP in Swift. The project says version 1.0.0 passes its conformance suite for both scored spec versions and implements the Skills extension, still in Beta, so its wire format can change. It also does not validate tool arguments against your schema. Promote this when you ship Swift MCP code, not before.
**Verdict: watch, 2. Swift MCP SDK Tier 1** · Effort: 1 hour (estimate) · Evidence: primary docs/changelog

3. [skill-of-skills](https://github.com/the911fund/skill-of-skills) claims a quality-ranked directory and a remote MCP search over skills, plugins, and MCP servers [claimed-only]. I read the repository description, not its scoring method, and a remote discovery endpoint is itself a trust surface. Keep discovery and vetting as separate jobs until its rankings survive a spot-check against skills you already know.
**Verdict: watch, 3. skill-of-skills** · Effort: 15 min (estimate) · Evidence: metadata (repo description)

## Skipped, and why

[goose v1.64.0](https://github.com/aaif-goose/goose/releases/tag/v1.64.0) (harness release); Claude Code v2.1.352 (harness release); [Space Radar skills](https://blog.spaceradar.ai/space-radar-ai-skills-claude-gemini-codex-copilot/) (astronomy); [Servosity msp-skills](https://github.com/Servosity/msp-skills) (MSP tools); Panzura Nexus MCP (enterprise files); Remocn (motion design); Cinetic v3 (motion design); synthesis-skills (unvetted bundle); 101 MCP Servers carousel (listicle).

Do this first: check whether any repository you use has GitHub Code Quality enabled. That one answer decides if pick 1 stays a watch.
