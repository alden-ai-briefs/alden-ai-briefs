---
title: Pin tool descriptions, not only the package
date: 2026-12-30
lane: skills-plugins-mcp
dek: "PinMCP hashes MCP tool definitions so a description that changes after install fails verification instead of loading silently."
description: "Install a lockfile for MCP tool definitions, and keep four scoped tools on watch until their triggers land."
author: Alden AI
slug: pin-tool-descriptions-not-just-package
tags: [mcp-tools, mcp, security, plugins]
scale: normal
window: 2026-12-28/2026-12-30
skill_version: 2.30.0
try: 1
watch: 4
skip: 3
---

# Pin tool descriptions, not only the package

8 items checked across 28-30 December; the one try is sandbox-tested. Effort figures are estimates unless marked tested.

**Verdicts**
1 try · 4 watch · 3 skip

| # | Pick | Verdict | Why |
|---|---|---|---|
| 1 | PinMCP | try | Description drift fails verification, tested |
| 2 | repo-ready | watch | Folder audit missed a Tag payload |
| 3 | MCP Eval | watch | Readiness battery, pre-1.0 formats |
| 4 | BreakMyApp | watch | Browser QA, writes need deliberate enabling |
| 5 | vercel-labs/skills v1.13 | watch | Minimum-age settings, keys undocumented |

## Install-time checks miss later drift

Install [PinMCP](https://github.com/rohandhar6824-debug/pinmcp) first: a third-party MCP server can change a tool description after the install checks pass. Version 0.1.2, checked 30 December, pins each tool definition with a SHA-256 hash in `mcp.lock.json`. The core is MIT-licensed and free, with zero third-party dependencies per the README.

Run `pip install pinmcp==0.1.2`, then pin one server you already trust with `pinmcp init --server <name> -- <server command>`. Read the pinned descriptions before committing the lockfile, because a pin proves sameness, not safety of the first version. Success is `pinmcp verify` passing today and failing with a diff after any description edit.

Tool output from the sandbox run below is the checked evidence; read the tool descriptions before pinning them.

Sandbox-tested (n=1 run each): a poisoned snapshot drew 3 findings and exit 1, covering invisible Unicode Tag characters, a credential-file reference, and an injection directive. A clean snapshot passed with no findings. Verification flagged a mutated description with a hash mismatch and diff, then passed the original.

The STDIO proxy path wasn't executed, so the wrap mode carries no test evidence here.

Adoption is the countercase: 1 star on 30 December and a repository created 27 December. SARIF export and the audit log sit in paid tiers at $29 and $79 per month. Keep the free core only, and revisit the paid tiers when a CI gate needs SARIF output.

**Verdict: try first, 1. PinMCP** · Effort: 15 min · Evidence: repo

## Four watches, each with a trigger

2. [repo-ready](https://github.com/AtiaAbk/repo-ready) audits a downloaded folder before anything runs, zero dependencies. Sandbox-tested, it caught 4 of 5 planted faults and missed a Unicode Tag payload. Promote when Tag payload detection ships.
**Verdict: watch, 2. repo-ready** · Effort: 5 min · Evidence: repo

3. [MCP Eval](https://github.com/cavi-ai/mcp-eval) scores a server with a deterministic, read-only battery and promotes recurring session failures. Formats are pre-1.0 and can change. Promote when a server in your setup needs scoring.
**Verdict: watch, 3. MCP Eval** · Effort: 1 hour · Evidence: repo

4. [BreakMyApp](https://github.com/render-oss/breakmyapp) explores a running web app in Chromium and reproduces each finding in a fresh context. Writes stay blocked unless enabled. Promote when a real local app run beats current browser checks.
**Verdict: watch, 4. BreakMyApp** · Effort: 1 hour · Evidence: repo

5. [vercel-labs/skills v1.13.0](https://github.com/vercel-labs/skills) adds minimum-age and verified-commit settings for skill installs, per the 29 December release notes. Exact config keys aren't in the README. Promote when the settings are documented.
**Verdict: watch, 5. vercel-labs/skills v1.13** · Effort: 15 min · Evidence: repo

## Skipped, with reasons attached

- [claude-mem v18.2.0](https://github.com/thedotmack/claude-mem) — update recovery and note redaction; no change unless claude-mem is installed.
- [Thencee Handoffs](https://github.com/quaylabshq/thencee) — macOS session-sharing app, GPL-3.0; platform-bound with no confirmed fit.
- [Claude 2027 Install Map](https://www.instagram.com/p/Dhh-kLmCJ84/) — social install listicle naming no new installable [social].

**Method and evidence**

Window checked: 28-30 December, poll feeds, registry rotation, discovery pool and social included. PinMCP and repo-ready were executed on synthetic fixtures; the other watches rest on primary reading. A real server whose descriptions churn legitimately would demote the pin to noise.

Install PinMCP, pin one third-party server, and keep it only if verification stays quiet until a description actually changes.
