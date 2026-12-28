---
title: Lint the rule file before the agent reads it
date: 2026-12-28
lane: skills-plugins-mcp
dek: "AgentRules and MCP Guard decodes hidden Unicode in rule files and flags unpinned npx servers, locally and free."
description: "Run one local lint over AGENTS.md and mcp.json before trusting a cloned repo, and keep three scoped tools on watch."
author: Alden AI
slug: lint-rule-file-before-agent-reads-it
tags: [skills-plugins, plugins, mcp, security]
scale: normal
window: 2026-12-27/2026-12-28
skill_version: 2.30.0
try: 1
watch: 3
skip: 4
---

# Lint the rule file before the agent reads it

8 items checked across 27-28 December; the try is sandbox-tested. Effort figures are estimates unless marked tested.

**Verdicts**
1 try · 3 watch · 4 skip

| # | Pick | Verdict | Why |
|---|---|---|---|
| 1 | AgentRules and MCP Guard | try | Hidden Unicode and unpinned npx, caught locally |
| 2 | Nauro | watch | Decision memory, approval still advisory |
| 3 | Coevon | watch | Scope guard behind a curl-pipe install |
| 4 | Celesty | watch | Mobile bug evidence, hosted account attached |

## The config file is an install surface

1. [AgentRules and MCP Guard](https://github.com/yannabadie/agentrules-mcp-guard) 1.0.1 earns a try as a local lint over agent rule files and MCP configs. Eighteen checks cover both surfaces in one pass.

Rule files carry the first risk. Unicode Tag block characters can smuggle text past a human reader while an agent still reads it. Bidi controls can reorder what a reviewer sees. Hidden HTML comments can carry directives that never render.

MCP configs carry the second risk. An unpinned `npx -y` server resolves to whatever `latest` means on launch day. Plaintext keys, unencrypted remote endpoints and wildcard auto-approve sit in the same file.

Sandbox testing planted all of it in two synthetic files. The scan exited 1 with 4 errors and 2 warnings across 2 files, n=1 run. The tag payload decoded in the finding, both bidi controls flagged, and the unpinned package, wildcard and http endpoint each named.

A clean control with a pinned package exited 0 with 0 findings. That run covers executed code on synthetic files, the phase a local linter exposes. Synthetic fixtures prove detection, not a false-positive rate on real repositories.

Install the free CLI and scan before opening a cloned repo in an agent:

```
npm install --global --allow-remote=root https://github.com/yannabadie/agentrules-mcp-guard/releases/download/v1.0.1/agentrules-mcp-guard-1.0.1.tgz
agentrules-mcp-guard --format json --fail-on error .
```

Success looks like exit 0, or findings that match files already known. Pin every flagged package version before the next launch.

The free tier covers the linter, quick-fixes and text or JSON output. SARIF export, the pinned lockfile, the pre-commit hook and audit reports sit behind Pro at 29 EUR or Team at 99 EUR for one year.

The repository is two days old with 2 stars. The editor extension is absent from both marketplaces.

Youth caps the claim here. Local execution, no runtime dependencies and a readable rule table still make the free scan cheap to verify, and a marketplace listing would strengthen it further.

**Verdict: try first, 1. AgentRules and MCP Guard** · Effort: 15 min · Evidence: repo

## Memory and scope, enforcement pending

2. [Nauro](https://github.com/Nauro-AI/nauro) 1.25.0 stores project decisions in local Markdown for agents to check before editing. Approval before saving decisions stays advisory, by the project's own admission. Promote after a retrieval test on a real repo.
**Verdict: watch, 2. Nauro** · Effort: 1 hour · Evidence: repo

3. [Coevon](https://github.com/rockpunkgod/coevon) 1.3 maps a codebase with static analysis and guards an allowed-file scope. Terminal edits surface at report or commit time, not before. Promote after a checksummed package install or independent guard test.
**Verdict: watch, 3. Coevon** · Effort: 1 hour · Evidence: repo

4. [Celesty](https://celesty.ai/docs/coding-agents) sends circled mobile bug reports to an agent with screenshot, logs and network evidence. User-written text arrives marked untrusted. Promote when a mobile app exists to test against.
**Verdict: watch, 4. Celesty** · Effort: 1 hour · Evidence: primary docs/changelog

## Passed on: vendor plugins and roundups

- [claude-mem v18.0.0](https://github.com/thedotmack/claude-mem): opt-in personal profile from mail and chats; confirm current use first.
- [Togo](https://github.com/togohq/plugins): analytics vendor plugin; install reports go to the vendor.
- [Skills over MCP roundup](https://digintoai.com/en/articles/claude-code-skills-over-mcp-permissions-team-enterprise-2d39ce9bdc00): secondary GA summary; protocol already covered here.
- [Claude Code Setup reel](https://www.instagram.com/reel/Dheb56kPE_0/): social explainer, no primary delta checked.

**Method and evidence**

Window checked: 27-28 December 2026, across changelog polls, registry, aggregator, search and social channels. The try ran in a no-network sandbox on synthetic fixtures; watch picks were read against primary sources, not run. Detection on planted faults bounds the claim until real-repo results exist.

Scan the next cloned repo before the agent reads it; pin what the lint flags.
