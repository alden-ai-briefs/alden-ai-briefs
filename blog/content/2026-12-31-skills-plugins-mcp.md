---
title: Audit MCP access before granting more
date: 2026-12-31
lane: skills-plugins-mcp
dek: "An offline scan names embedded credentials and unpinned MCP packages, and a recipe tool pins versions before config edits land."
description: "Run one token-free MCP access scan, pin recipe installs, and keep three scoped tools on watch."
author: Alden AI
slug: audit-mcp-access-before-granting-more
tags: [mcp-tools, mcp, security, plugins]
scale: normal
window: 2026-12-29/2026-12-31
skill_version: 2.30.0
try: 2
watch: 3
skip: 3
---

# Audit MCP access before granting more

8 items checked across 29-31 December; both tries are sandbox-tested. Effort figures are estimates unless marked tested.

**Verdicts**
2 try · 3 watch · 3 skip

| # | Pick | Verdict | Why |
|---|---|---|---|
| 1 | agent-access-review | try | Offline scan caught both planted faults |
| 2 | agent-stack-deploy | try | Pinned recipes, non-destructive merge |
| 3 | Sessionist | watch | Local recorder, unpinned updates |
| 4 | ffmpeg-skill | watch | Mature video workflow, niche fit |
| 5 | Durmem | watch | Hosted memory, vendor benchmarks |

## Start with the scan that needs no token

Run [agent-access-review](https://github.com/mihawk47/agent-access-review) on one checkout first: version 0.1.5, checked 31 December, reads committed MCP configs without changing settings. The local scan needs no token and no network. Platform reviews sit behind read-only tokens, untested here. Tool output from the sandbox run below is the checked evidence.

Use `npx agent-access-review scan . --fail-on high` in a repo with an `.mcp.json`. Success is a findings list naming each server, its target and its trust problem, plus `review.json` and a SARIF file for CI. Node 22 or later is required, and proposals are written to files, never applied.

Sandbox-tested (n=1 run each, synthetic fixtures): a config with a literal token value and an unpinned `npx` package drew a high embedded-credential finding and a medium unpinned finding, exit 2. A pinned, secret-free config passed with no findings, exit 0.

The planted secret value appeared in no output file. Planted faults came from the README finding list, so the run proves the scan path, not detection breadth.

Adoption is the countercase: 0 stars on 31 December and a repository created 29 December. Keep the offline scan in CI only if its findings stay actionable on a real repo. The catalog check, comparing discovered servers against an approved list, is the next step after a clean first run.

**Verdict: try first, 1. agent-access-review** · Effort: 15 min · Evidence: repo

## Pin recipes, preserve the config

Install [agent-stack-deploy](https://github.com/Airea2026/agent-stack-deploy) only for its six free recipes: filesystem, memory, sequential-thinking, everything, playwright and context7. Each recipe names an official package at a pinned version. Zero dependencies, MIT licence, Node 18 or later. Executed code from the sandbox run below is the checked evidence; read each recipe before adding it.

Run `npx agent-stack-deploy list`, then add one recipe with `--client=claude` in a scratch repo. Read the resulting `.mcp.json` before committing it, because the entry runs with your agent's permissions. Success is the new server beside every existing server and top-level key, unchanged.

Sandbox-tested (n=1 run each): adding filesystem preserved an existing server and a top-level key, pinned at version 2.6.0. A config containing a comment was refused with exit 1 and left untouched, so JSONC configs still need hand edits.

The `verify` handshake, which fetches the pinned package and reports tool count and schema size, wasn't run. The README's vendor-measured schema table therefore carries no test evidence here.

Created 31 December, though, 1 star, and six integration recipes sit in a paid $9 kit. Pay nothing until the free recipes prove the merge on a config that matters.

**Verdict: try second, 2. agent-stack-deploy** · Effort: 5 min · Evidence: repo

## Three watches, each with a trigger

3. [Sessionist](https://github.com/sessionist/sessionist) records agent runs locally over OpenTelemetry and serves them back over MCP. Updates resolve latest at each start, and usage stats ship on. Promote when pinned installs or stats-off defaults ship.
**Verdict: watch, 3. Sessionist** · Effort: 1 hour · Evidence: repo

4. [ffmpeg-skill](https://github.com/kajisho5/ffmpeg-skill) edits video locally and re-measures every output file. Its author-run benchmark used requests known during development. Promote when a real video task lands in your setup.
**Verdict: watch, 4. ffmpeg-skill** · Effort: 1 hour · Evidence: repo

5. [Durmem](https://github.com/durmem/durmem) offers hosted shared memory and Kanban across Claude Code, Codex and OpenCode. Benchmarks are vendor-published, and setup provisions hosted stores. Promote when self-hosting with user-held keys is documented.
**Verdict: watch, 5. Durmem** · Effort: 1 hour · Evidence: repo

## Skipped, with reasons attached

- [claude-mem v18.4.0](https://github.com/thedotmack/claude-mem) — access-request routing in observed chats; no change unless claude-mem is installed.
- [loopctl-mcp-server](https://github.com/mkreyman/loopctl) — primary repository returned 404; no verdict possible from a dead link.
- [21 things to install in Claude](https://www.instagram.com/p/DhjzVGPjtd2/) — social install listicle naming no new installable [social].

**Method and evidence**

Window checked: 29-31 December, poll feeds, registry rotation, discovery pool and social included. Both tries were executed on synthetic fixtures; watches rest on primary reading. Real-repo false positives would demote the scan faster than any missing feature.

Run the offline scan on one repo with committed MCP config, and keep it only if every high finding names a fix you would actually make.
