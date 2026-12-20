---
title: "Your MCP server can ship its own manual now"
date: 2026-12-20
lane: skills-plugins-mcp
dek: "The official Python SDK adds provisional skills-over-MCP with digest checks, and three catalogs show why integrity is not safety."
description: "One SDK upgrade worth taking if you build MCP servers, plus three watches where a hash, a plan, or a receipt proves less than it looks."
author: Nasif Rahman
slug: mcp-server-ships-its-own-manual
tags: [mcp, agent-skills, security]
scale: normal
window: 2026-12-18/2026-12-20
skill_version: 2.23.0
try: 1
watch: 3
skip: 2
---

Extensions: Skills, Plugins & MCP · 20 December 2026

# Your MCP server can ship its own manual now

I checked 6 items today; 1 is worth trying, untested by me.

**In short**
- The official MCP Python SDK can now serve Agent Skills beside its tools, with file sizes and SHA-256 digests checked on download.
- That check proves you got the file the server listed. It does not prove the instructions inside are safe to follow.
- Three watches make the same point from different angles: a plan preview, a citation check, and a knowledge receipt.

Yesterday the client side went generally available. Today the server side caught up. That pairing matters more than either release alone. Skills can now travel with the tool they explain, and change when the server changes.

## 1. Take the SDK, pin the provisional parts

Try this first if you build or host a Python MCP server. [MCP Python SDK v2.4.0](https://github.com/modelcontextprotocol/python-sdk/releases/tag/v2.4.0) adds provisional Agent Skills support under SEP-2640: install `mcp[skills]`, serve skills from disk or from a `SkillDefinition`, and let clients consume them through `SkillsClientExtension`, which verifies downloaded file sizes and SHA-256 digests. You also get a batteries-included OAuth client and provisional middleware for inspecting or rejecting outbound calls, so you don't have to hand-roll that plumbing.

The countercase is in the same release notes. Skills, the extensions API, and middleware are all marked provisional, so their shape can still move in a 2.x minor. Wrap them thinly and pin the exact version. Python 3.10 is dropped, and pip or uv on 3.10 will quietly keep installing 2.3.0, so an environment can look upgraded when it is not. Check your interpreter before you check anything else. I vetted the release notes and registration metadata here, not executed code or tool output.

**Verdict: try first, MCP Python SDK v2.4.0** · Effort: 15 min (estimate) · Evidence: primary docs/changelog

## Integrity checks are not safety checks

2. [Agentic Awesome Skills](https://github.com/sickn33/agentic-awesome-skills): its README lists 3,873+ skills (checked 20 Dec) and AAS Core previews a validated selection plan before anything changes. Core does not rank skills, apply stays experimental, and structural validity does not certify safety. Promote when apply leaves experimental.

**Verdict: watch, Agentic Awesome Skills** · Effort: 1 hour (estimate) · Evidence: repo

3. [ZeroGrep](https://github.com/yigitkucuk/zerogrep) verifies cited `file:line` against disk before returning it over MCP. Right idea, early days: created 2026-12-15, needs a paid SubQ key, and repo content leaves your machine. Promote on an independent benchmark or a local mode.

**Verdict: watch, ZeroGrep** · Effort: unknown until docs checked · Evidence: repo

4. [Knolo](https://github.com/HiveForensics-AI/knolo-core) mounts digest-pinned knowledge read-only over MCP and receipts each query. Its README admits verification proves integrity, not truth. Promote when you need to share a vetted pack between agents.

**Verdict: watch, Knolo** · Effort: commitment · Evidence: repo

## What this costs you

None of this removes the judgment call. A digest, a plan preview, and a receipt all answer "is this the artifact I expected?" None answers "should my agent obey it?" That second question is still yours. Per skill, per server. Budget the vetting time or do not connect the server.

## Two skips, named

[MCPize skills](https://github.com/mcpize/mcpize-skills) (vendor pipeline, hosted features behind a paid plan, no edge over official SDK docs); [searchVIU SEO and GEO MCP](https://www.searchviu.com/en/seo-geo-mcp/) (search algorithm lookups, outside your coding stack).

Start with the SDK upgrade if you host a Python server. Keep the other three on watch until their checks prove something about safety, not just identity.
