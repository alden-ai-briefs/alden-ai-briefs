---
title: The skill installer finally asks first
date: 2026-12-21
lane: skills-plugins-mcp
dek: Vercel's skills CLI now gates flagged installs by risk tier, and four new vetting tools show where that gate still ends.
description: Upgrade the skills CLI for its audit gate, then see which of today's scanners and vaults earn a watch instead of an install.
author: Nasif Rahman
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

I checked 9 items across Dec 20-21; one is worth trying, untested by me.

**In short**
- [vercel-labs/skills v1.12.1](https://github.com/vercel-labs/skills/releases/tag/v1.12.1) prompts before flagged installs and blocks critical ones in agent runs.
- The gate has named exits: bypass flags, and lockfile installs skip audits entirely.
- Four new vetting tools stay on watch. None has measured detection quality yet.

A skill runs with your agent's permissions. The installer asking first is not bureaucracy. It is the whole point.

## Upgrade the installer, keep the bypass unused

1. [vercel-labs/skills v1.12.1](https://github.com/vercel-labs/skills/releases/tag/v1.12.1) shipped today, Dec 21, carrying everything since v1.11.0. Interactive runs prompt on flagged skills across `add`, `update` and `use`, and the default answer is No. Non-interactive and host-agent runs warn on medium and high risk, then block on critical. That last part matters most for your setup. An agent installing skills for you is exactly the run where nobody reads a warning.

The countercase is in the same release notes. `-y`, `--bypass-audit` and `audit.exclude` all walk around the gate, and `skills install` from a lockfile skips audits altogether. I read that as a reason to upgrade and then treat those flags as banned in your own commands, not as a reason to stay on the old version. The release also standardises on the universal `.agents/skills` directory and adds `skills migrate` to consolidate legacy folders, which quietly removes one excuse for skills hiding in five places. What the notes don't give is any measure of how good the audit itself is. A gate that waves through a poisoned description is a speed bump, so SkillSpector-style vetting before install still earns its place beside it. I checked the registration surface here, the descriptions and schemas a skill presents before anything runs. The executed code is still yours to inspect.

**Verdict: try first, vercel-labs/skills v1.12.1** · Effort: 5 min (estimate) · Evidence: primary docs/changelog

## Four vetting tools, none measured yet

2. [CanaryCell 1.0.1](https://pypi.org/project/canarycell/) scans `SKILL.md` files and MCP servers offline. It is zero-dependency, exposes read-only MCP tools, and scores trust from 14 static rules. Its release files carry no provenance, and no false-positive rate is stated. Promote when a provenance-attested release reports measured catch and false-positive rates.
**Verdict: watch, CanaryCell** · Effort: 15 min (estimate) · Evidence: repo

3. [SkillFoundry 0.5.0](https://pypi.org/project/skillfoundry/0.5.0/) keeps your skill library in a local vault and serves slices over MCP, with quarantine checks before staging. Its maintainer-reported routing fell from 83.67% on dev tasks to 54.50% on an unseen-family holdout, and that corpus is not in the repo. Promote when an independent run counts retrieval misses on a real skill set.
**Verdict: watch, SkillFoundry** · Effort: commitment · Evidence: repo

4. [agent-readiness-mcp 0.1.8](https://github.com/alipajand/agent-readiness-action) audits `AGENTS.md`, `CLAUDE.md` and MCP settings offline, inside roots you name, in a worker that cannot write files or start processes. The readiness score is a proxy; whether it predicts fewer agent failures isn't measured. Promote when a hand-checked audit of one real repo shows findings worth fixing.
**Verdict: watch, agent-readiness-mcp** · Effort: 15 min (estimate) · Evidence: repo

5. [RakTikoo/skillsentry](https://github.com/RakTikoo/skillsentry) patches mechanical skill problems on a copy, then re-runs its unchanged scanner to prove the pattern is gone. It is two days old, and its own README says the MCP server is not yet in a published release, whatever the aggregator listing implied. Promote when that release ships or its user test reports.
**Verdict: watch, SkillSentry** · Effort: 1 hour (estimate) · Evidence: repo

## What the gate does not settle

Today's batch splits cleanly. The established installer added a real control at the moment of install. The newcomers each attack a real gap, scanning, routing, readiness, remediation, and each asks you to trust an unmeasured score or a generated benchmark. I'd rather have the boring gate now. The clever tools can wait until they publish error rates. Denial is not the same as defence, though: a blocked critical skill tells you the audit fired, not that the medium ones it waved through were safe.

## Skipped, and why

[claude-mem v17.17.0](https://github.com/thedotmack/claude-mem/releases/tag/v17.17.0) (year-in-review invitation with telemetry layout measurement, no capability worth a slot); [WarpCloud](https://serverdex.io/server/co-warpcloud-warpcloud) (sign-in personal cloud, no coding fit shown); [StructMint Automation](https://hol.org/registry/plugins/structmint%2Fstructmint-automation) (B2B utilities bundle outside your stack); [Skills-over-MCP GA reposts](https://www.threads.com/@toris.kr/post/DhLgbtYjKo-) (Dec 20 recycling of the Dec 18 announcement already covered here).

Upgrade the skills CLI today, run your next install without `-y`, and read what the audit says before you answer its prompt.
