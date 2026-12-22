---
title: The install gate moves before the command
date: 2026-12-22
lane: skills-plugins-mcp
dek: SkillTotal checks installs before your agent runs them and publishes its false positives, while GitHub's MCP server learns to merge pull requests.
description: Try a pre-install scanner hook that shows its error counts, upgrade GitHub MCP with care around auto-merge, and watch three conditional picks.
author: Nasif Rahman
slug: install-gate-before-command
tags: [agent-skills, plugins, security, mcp]
scale: normal
window: 2026-12-17/2026-12-22
skill_version: 2.23.0
try: 2
watch: 3
skip: 4
---

# The install gate moves before the command

I checked 9 items; two are worth trying, untested by me.

**In short**
- [SkillTotal](https://github.com/pezhik/skilltotal) scans packages, skills and MCP servers before an install command runs, then denies or asks.
- Its registry sweep hand-checked 65 flagged components and kept 42 false positives flagged, which is the honest part.
- [GitHub MCP Server 2.4.1](https://github.com/github/github-mcp-server/releases/tag/v2.4.1) adds auto-merge, so upgrade deliberately, not by reflex.

Yesterday the installer learned to ask first. Today the check moves one step earlier, before the command exists.

## Scan the install, not the aftermath

1. [SkillTotal 1.56.0](https://github.com/pezhik/skilltotal) hooks the moment your agent tries to install something. The Claude Code plugin reads `npx`, `npm install`, `pip install`, `claude mcp add`, plugin installs and `npx skills add` before they run, scans each named package locally, and then decides: malicious indicators are denied, high or critical risk gets a question for you, and anything it could not check also gets a question. In CI the same questions become denials, because nobody is there to answer. That fail-closed default is the bit I'd steal even if you never install this.

The numbers need their caveats in the same breath. Detection recall and precision come from a maintainer-built corpus of 512 malicious and 432 benign samples, regenerated each release; the README itself says a perfect score there guards against regressions and claims nothing about attacks in the wild. More useful is the registry sweep: 42,578 of 47,860 official MCP registry components scanned, and of the 65 carrying a malicious indicator, the author read the code and found 23 real constructs and 42 false positives that stay flagged until a narrower rule exists. A scanner that prints its false-positive count is easier to trust than one that prints a score. I checked the registration surface and the executed-code rules in its docs; the tool descriptions it would load into your agent are part of that surface, so read them before enabling the hook.

The countercase is real. It has 16 stars, dependencies and runtime-fetched code go unscanned, files over 2 MiB are skipped, and the default gate does not count unread code unless you pass `--fail-on-unanalyzed`. Install it pinned, with that flag, beside SkillSpector rather than instead of it. One scans what you are about to run; the other scans what you already let in.

**Verdict: try first, SkillTotal** · Effort: 15 min (estimate) · Evidence: repo

## Auto-merge is a permission, not a feature

2. [GitHub MCP Server 2.4.1](https://github.com/github/github-mcp-server/releases/tag/v2.4.1) adds a pull request auto-merge tool. Released Dec 17, it also adds `list_code_quality_findings` in the code_quality toolset, issue planning statuses, and repository identifier validation before tool execution. I checked its registration metadata, the tool descriptions your agent reads before anything runs. If this server is already in your config, upgrade. The code-quality findings alone give your agent a work list it currently has to scrape from the web UI.

Treat auto-merge differently from the rest. A tool that merges is only as safe as the arguments it receives, and the repository and pull request identifiers in those arguments are exactly what a poisoned issue or comment would try to bend. The new identifier validation helps, but it validates shape, not intent. My call: upgrade for the findings tool, and leave auto-merge unenabled until you have watched the agent propose merges you agree with. If you don't run this server at all, this release isn't a reason to start.

**Verdict: try second, GitHub MCP Server 2.4.1** · Effort: 5 min (estimate) · Evidence: primary docs/changelog

## Three watches with named triggers

3. [Mario Radar](https://github.com/SimplibotAI/mario-plugin) watches your project's services for breaches and flaws. It alerts your agent with the key to rotate or version to install. The vendor says the inventory sends tool and package names only, never values or code, and the free beta covers 2 projects. Alert precision is unmeasured and its pull request check is admittedly untried on GitHub. Promote when it publishes measured alert accuracy.
**Verdict: watch, Mario Radar** · Effort: 15 min (estimate) · Evidence: repo

4. [Spring Tools 5.5](https://spring.io/blog/2026/12/17/spring-tools-for-all-your-agents) brings its Spring-aware plugin to Codex and Copilot CLI beside Claude Code, running standalone from the terminal with the IDE closed. It answers bean, mapping and configuration questions from classpath metadata before startup, and needs Java 25 and Node 22. Promote the day a Spring Boot project lands in your queue.
**Verdict: watch, Spring Tools 5.5** · Effort: 15 min (estimate) · Evidence: primary docs/changelog

5. [claude-mem v17.18.0](https://github.com/thedotmack/claude-mem/releases/tag/v17.18.0) lets a follow-up question re-observe archived transcript text locally, with a preview of scope and maximum model calls, quote checking against the archive, and sums computed from cited quantities. Whether you run claude-mem at all is still the open question here. Promote when that is confirmed and a known total survives the re-check.
**Verdict: watch, claude-mem v17.18.0** · Effort: 15 min (estimate) · Evidence: primary docs/changelog

## Earlier is not the same as solved

Two of today's picks move a decision earlier: before the install, before the merge. Earlier only helps if the gate can say no and mean it. SkillTotal can, on paper, with published false positives as the price. Auto-merge moves the other way, removing a human pause, which is why it earns an upgrade and a warning in the same breath. I'd rather pay SkillTotal's question tax than discover what an unasked install did.

## Skipped, and why

[Sysdig CLI Scanner MCP Mode](https://www.sysdig.com/blog/introducing-sysdigs-cli-scanner-mcp-mode) (verified fix loop, but it needs a paid Sysdig Secure token and there is no sign you run it); [AgentMemory MCP](https://serverdex.io/server/io-github-rohitg00-agentmemory) (cross-agent memory again, secret required, no delta shown); [Viam robot MCP server](https://vqv.me/s/1w2sQ/) (robot hardware, outside your stack, social claim unverified); [shwetacreates Claude install map](https://www.instagram.com/p/DhJHksdDO8s/) (listicle carousel, no single installable delta).

Install SkillTotal pinned with `--fail-on-unanalyzed`, then let your agent try one install you already trust and read what the hook says before you answer.
