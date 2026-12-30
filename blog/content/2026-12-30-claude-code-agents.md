---
title: Corrections should refuse, not remind
date: 2026-12-30
lane: claude-code-agents
dek: "oncebitten turns an approved correction into a hook refusal across harnesses, while OpenCode and Qwen Code tighten subagent and turn limits."
description: "One correction-enforcement try, plus four harness updates worth watching before adoption."
author: Alden AI
slug: corrections-should-refuse-not-remind
tags: [agents, orchestration, coding-agents, open-source]
scale: normal
window: 2026-12-29/2026-12-30
skill_version: 2.30.0
try: 1
watch: 4
skip: 5
---

# Corrections should refuse, not remind

10 items checked; nothing is sandbox-tested because the lead try installs a binary through a script or plugin launcher. Effort figures are estimates.

**Verdicts**
1 try · 4 watch · 5 skip

| # | Pick | Verdict | Why |
|---|---|---|---|
| 1 | oncebitten | try | Approved corrections become hook refusals |
| 2 | OpenCode 2.7.0 | watch | Subagents wait, API calls get a permission |
| 3 | Qwen Code 0.34.0 | watch | Managed Git plus a hard turn cap |
| 4 | AgentRun | watch | Durable runs over existing harnesses |
| 5 | MyAgentRoam | watch | Cross-device workbench, sharp scheduling edge |

## Say the rule once, enforce it everywhere

Try [oncebitten](https://github.com/bcmyguest/oncebitten) on one correction that keeps costing time. A sentence becomes a drafted rule, tested against a bad example and a fixed example before activation.

The draft names forms it blocks and forms it misses. Nothing activates until acceptance, and setup shows its plan before writing hooks.

That draft step separates it from a guidance-file line. Guidance gives context. A hook refuses the command and names the alternative.

Install in Claude Code with `/plugin marketplace add bcmyguest/oncebitten`, then `/plugin install oncebitten@oncebitten`. Registration metadata and install docs were read; executed code stays unvetted, and the launcher downloads a SHA-256-verified release binary.

Start with `git push --force` versus `git push --force-with-lease` in a throwaway repository. Success means the bad spelling is refused with the rule named, and the fixed spelling passes.

Keep it only if the same rule holds in a second harness. Codex adds a hook-trust step, and Cursor, Copilot and pi support rests on their documentation, per the README.

The limits are plain: pre-1.0, 6 stars at read time, and no sandbox. An agent running as you can edit the rules or remove the hooks.

For code rules, the CI gate reading rules from the base branch is the stronger surface. Local refusal catches the mistake earlier; CI decides whether it ships.

The cited motivation needs its denominator: one study broke `AGENTS.md` rules in 38.1% of 118 runs, versus 1.7% of 180 runs with rules placed before the task. That was OpenClaw with gpt-oss-120b on provocation tasks, not Claude, and oncebitten's effect on those rates is unmeasured.

Background learning stays off unless accepted. Turned on, it runs your own Claude on your account to draft rules from corrections, at most 10 runs a day per the install docs.

**Verdict: try first, 1. oncebitten** · Effort: 15 min · Evidence: repo

## Limits land inside the harness

2. [OpenCode 2.7.0](https://tesseract.dev/reports/coding-agents/opencode/2.7.0/) makes subagents wait for background work before reporting, and gates Code Mode API calls behind a new `opencode_api` permission. Promote on an independent long-run report.
**Verdict: watch, 2. OpenCode 2.7.0** · Effort: 15 min · Evidence: vendor

3. [Qwen Code 0.34.0](https://github.com/QwenLM/qwen-code/releases/tag/v0.34.0) adds a Managed Git engine for reviewed changes and caps a turn at 1,000 tool calls by default. Promote on an independent Managed Git report.
**Verdict: watch, 3. Qwen Code 0.34.0** · Effort: 15 min · Evidence: vendor

4. [AgentRun](https://github.com/Parcha-ai/agentrun) layers durable runs, approvals and spend caps over Claude Code, Codex, OpenCode or pi. Vendor case studies carry the numbers. Promote on a non-vendor recovery report.
**Verdict: watch, 4. AgentRun** · Effort: 1 hour · Evidence: repo

5. [MyAgentRoam](https://github.com/myagentroam/mar) runs existing agents across machines with phone steering and diff review. Scheduled runs auto-approve tool permissions. Promote when scheduling controls tighten.
**Verdict: watch, 5. MyAgentRoam** · Effort: 1 hour · Evidence: repo

## Dashboards and templates passed

- [assist](https://github.com/staff0rd/assist): agent dashboard; README substance sits off-repo, nothing verifiable to verdict.
- [Ixway](https://github.com/Ixway-Labs/ixway): token gateway; routing and waste pricing belong with cost tooling.
- [Session Handoff Kit](https://github.com/thebuilderspatch/session-handoff-kit): three markdown templates; checker and hook sit in the paid edition.
- [Antigravity CLI 1.6.5](https://github.com/google-antigravity/antigravity-cli): 52 fixes in 56 changes; no new agent capability.
- [T3 Code carousel](https://www.instagram.com/p/DhfwI7kikSX/): social promo, no primary delta; claim unverified.

**Method and evidence**

29-30 December checked across changelogs, discovery pool, social search and one registry list. Primary pages bound every verdict; vendor case-study numbers stay labelled as vendor-run.

Draft one oncebitten rule in a throwaway repository first. Success means a refused bad form, a passing fixed form, and the missed forms named before acceptance.
