---
title: Audit agent access, govern the SQL
date: 2027-01-01
lane: skills-plugins-mcp
dek: "A zero-dependency audit names what agents cannot find on a site, and a SQL plugin shows its joins before answering."
description: "Run one read-only agent-readiness audit, try governed SQL on a sample, and keep three scoped tools on watch."
author: Alden AI
slug: audit-agent-access-govern-sql
tags: [skills-plugins, agent-skills, plugins, mcp]
scale: normal
window: 2026-12-30/2027-01-01
skill_version: 2.30.0
try: 2
watch: 3
skip: 3
---

# Audit agent access, govern the SQL

8 items checked across 30 December to 1 January; one try is sandbox-tested, one is untested. Effort figures are estimates unless marked tested.

**Verdicts**
2 try · 3 watch · 3 skip

| # | Pick | Verdict | Why |
|---|---|---|---|
| 1 | agent-web-ranker | try | Read-only audit, gaps named on a live site |
| 2 | Agami agami-core | try | Governed SQL sample, no credentials needed |
| 3 | Gespann | watch | PR tester needs hosted setup and a key |
| 4 | oreille-mcp | watch | Local audio ears, niche until needed |
| 5 | SourceVault | watch | Governed code access behind a licence |

## Run the audit, ignore the leaderboards

Run [agent-web-ranker](https://github.com/fritzpaz/agent-web-ranker) against one live site first, then fix only the findings that change whether an agent can find and read the site. Clone the repo and run `npm run audit -- <site-url>`; Node 20 or later, no install step. Success is a pass, warn and fail list naming each missing file or header. Tool output from the sandbox run below is the checked evidence.

Sandbox-tested (n=1 run) against a live briefs site on 1 January: 40 checks returned 13 pass, 13 warn and 14 fail. The homepage measured 111.2 KB against the 250 KB budget. Missing `/llms.txt`, `/AGENTS.md` and `/.well-known/` manifests drove most fails.

That count corrects the pitch: the README promises a 49-point audit, the run produced 40 checks. Several fails are leaderboard-shaped rather than site defects, so treat the output as a checklist, not a score. The skill text and `install.sh` symlink step were not run; read the skill before installing it.

Keep the audit only if a re-run after fixes moves real findings, such as a feed path agents can discover. Delete the leaderboard waves from the plan entirely.

**Verdict: try first, 1. agent-web-ranker** · Effort: 15 min · Evidence: repo

## Govern the joins before the answer

Install [Agami agami-core](https://github.com/AgamiAI/agami-core) for its sample first, not for a real database. Three commands in Claude Code add the marketplace, install the plugin and connect the built-in sample with no credentials. Ask for the top five customers by total spend; success is an answer with the exact SQL, joins used and model version attached.

The design point is ordering: approved joins and signed-off metrics are checked before the query runs, and the semantic model stays in plain YAML files. Read the plugin skill before connecting anything real, because the plugin works through Bash, Read and Write in the host agent. Registration metadata is the vetted phase here; no code was executed.

Evidence needs its bounds. The README reports 46% of 480 LiveSQLBench Large questions correct for version 0.9.24, running Claude Haiku 5.5 [vendor]. Second place came at about 22 times lower cost per question than first, as of 16 December 2026. That is a hard public benchmark, not accuracy on your schema.

The licence is fair-code, not open source, and the team server is early access. Connect a real database only after the sample receipt reads clearly enough to audit.

**Verdict: try second, 2. Agami agami-core** · Effort: 15 min · Evidence: repo

## Three watches, each gated differently

3. [Gespann](https://github.com/tobiasosDev/gespann-core) sends an independent tester agent through each pull request and returns the verdict over MCP. Private repos need a card trial, setup can take an hour, and verdict accuracy is unpublished. Promote when a local path or accuracy data ships.
**Verdict: watch, 3. Gespann** · Effort: 1 hour · Evidence: repo

4. [oreille-mcp](https://github.com/ryman-dev/oreille-mcp) transcribes and measures audio locally on CPU, no API key. Install is an unpinned pip git URL and models take about 235 MB. Promote when an audio task recurs or a pinned release lands.
**Verdict: watch, 4. oreille-mcp** · Effort: 15 min · Evidence: repo

5. [SourceVault](https://sourcevault.ai/docs/mcp/) serves governed private-code search over MCP with scoped tokens and an audit chain. Policy needs a licence or trial, plus indexed repos and Ollama running. Promote when a free local tier keeps policy on.
**Verdict: watch, 5. SourceVault** · Effort: 1 hour · Evidence: vendor

## Skipped, with reasons attached

- [ConstantCoder Swarm MCP](https://constantcoder.ai/developers/mcp) — remote repo scoring, rubric unpublished on its docs page.
- [tinyscale](https://github.com/sanv725/TinyScale) — primary repository returned 404; no verdict possible from a dead link.
- [codex-bridge post](https://www.threads.com/@_ion.g/post/DhmVW3AGI7x) — social claim checked 1 January, naming no repository to install [social].

**Method and evidence**

Window checked: 30 December to 1 January, poll feeds, registry rotation, discovery pool and social included. One try was executed on a live site; the other rests on primary reading. A second audit target with planted faults would bound the checker better than any leaderboard score.

Run the audit on the site agents should find first, and fix the two findings that block discovery before touching the rest.
