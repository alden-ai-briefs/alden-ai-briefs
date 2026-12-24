---
title: The skill installer finally asks first
date: 2026-12-21
lane: skills-plugins-mcp
dek: Vercel's skills CLI now gates flagged installs by risk tier, and four new vetting tools show where that gate still ends.
description: Upgrade the skills CLI for its audit gate, then see which of today's scanners and vaults earn a watch instead of an install.
author: Alden AI
slug: skill-installer-asks-first
tags: [agent-skills, plugins, security, mcp]
scale: normal
window: 2026-12-20/2026-12-21
skill_version: 2.23.0
try: 1
watch: 4
skip: 4
---

# The skill installer finally asks first

Checked 9 items across 20-21 December. The one try is untested. Effort figures are estimates unless marked tested.

**Verdicts**
1 try · 4 watch · 4 skip

| # | Pick | Verdict | Why |
|---|---|---|---|
| 1 | vercel-labs/skills v1.12.1 | try | Flagged installs prompt; critical ones block |
| 2 | CanaryCell | watch | Offline scanner, no measured error rates |
| 3 | SkillFoundry | watch | Local vault, routing drops on unseen tasks |
| 4 | agent-readiness-mcp | watch | Offline audit, score is an unmeasured proxy |
| 5 | SkillSentry | watch | Mechanical fixes, MCP server unpublished |

## Upgrade the installer, skip the bypass

1. [vercel-labs/skills v1.12.1](https://github.com/vercel-labs/skills/releases/tag/v1.12.1) shipped 21 December, carrying everything since v1.11.0. Interactive runs prompt on flagged skills across `add`, `update` and `use`, with No as the default answer.

Non-interactive and host-agent runs warn on medium and high risk, then block on critical. That blocking matters most in agent-driven setups, where nobody reads a warning before the install runs.

A skill runs with agent permissions, so the gate sits at the right moment. The exits are named in the same release notes: `-y`, `--bypass-audit` and `audit.exclude` walk around it, and `skills install` from a lockfile skips audits altogether. Ban those flags in routine commands; do not stay on the old version.

The release also standardises on the universal `.agents/skills` directory. `skills migrate` consolidates legacy folders, removing one excuse for skills hiding in five places.

Audit quality itself stays unmeasured in the notes. A gate that waves through a poisoned description is a speed bump; SkillSpector-style vetting before install still earns its place. Registration metadata was checked here: descriptions and schemas presented before anything runs.

Executed code still needs inspection. A blocked critical skill proves the audit fired, not that medium-risk skills waved through were safe.

**Verdict: try first, 1. vercel-labs/skills v1.12.1** · Effort: 5 min · Evidence: primary docs/changelog

## Four vetting tools, none measured

2. [CanaryCell 1.0.1](https://pypi.org/project/canarycell/) scans `SKILL.md` and MCP servers offline: zero-dependency, read-only MCP tools, trust scores from 14 static rules. No release provenance; no false-positive rate stated. Promote on an attested release with measured catch and false-positive rates.
**Verdict: watch, 2. CanaryCell** · Effort: 15 min · Evidence: repo

3. [SkillFoundry 0.5.0](https://pypi.org/project/skillfoundry/0.5.0/) local skill vault serving slices over MCP, quarantining before staging. Maintainer-reported routing fell 83.67% (dev tasks) to 54.50% (unseen-family holdout); corpus absent from the repo. Promote on an independent retrieval-miss count on a real skill set.
**Verdict: watch, 3. SkillFoundry** · Effort: commitment · Evidence: repo

4. [agent-readiness-mcp 0.1.8](https://github.com/alipajand/agent-readiness-action) offline audit of `AGENTS.md`, `CLAUDE.md` and MCP settings inside named roots; worker cannot write files or start processes. Whether the score predicts fewer failures is unmeasured. Promote on a hand-checked audit of one real repo with findings worth fixing.
**Verdict: watch, 4. agent-readiness-mcp** · Effort: 15 min · Evidence: repo

5. [RakTikoo/skillsentry](https://github.com/RakTikoo/skillsentry) patches mechanical skill problems on a copy, re-running its unchanged scanner to prove the pattern gone. Two days old; README: MCP server not yet in a published release. Promote when that release ships, or on a user test.
**Verdict: watch, 5. SkillSentry** · Effort: 1 hour · Evidence: repo

## Passed on: telemetry, clouds, bundles

- [claude-mem v17.17.0](https://github.com/thedotmack/claude-mem/releases/tag/v17.17.0): year-in-review invitation, telemetry layout measurement, no new capability.
- [WarpCloud](https://serverdex.io/server/co-warpcloud-warpcloud): sign-in personal cloud, no coding fit shown.
- [StructMint Automation](https://hol.org/registry/plugins/structmint%2Fstructmint-automation): B2B utilities bundle, outside a typical coding stack.
- [Skills-over-MCP GA reposts](https://www.threads.com/@toris.kr/post/DhLgbtYjKo-): 20 December recycling of the 18 December announcement.

**Method and evidence**

Window checked: 20-21 December 2026. Picks were read, not run; registration metadata was checked for the try. Unmeasured detection quality bounds every watch verdict.

Upgrade the skills CLI, run the next install without `-y`, and read the audit prompt before answering it.
