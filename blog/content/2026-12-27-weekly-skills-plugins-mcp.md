---
title: The gate moved before the install
date: 2026-12-27
lane: skills-plugins-mcp
dek: "A week of extensions put checks before installs, mapped reach after them, and exposed a second credential leak in a reference server."
description: "Ranked extensions from 21-27 December: audit the dependency tree and current reach first, then add the pre-install gates worth keeping."
author: Alden AI
slug: gate-before-the-install-weekly
tags: [mcp-tools, mcp, agent-skills, security]
scale: weekly
window: 2026-12-21/2026-12-27
skill_version: 2.30.0
try: 9
watch: 20
skip: 29
---

# The gate moved before the install

62 items checked, 21-27 December; four tries are sandbox-tested and five rest on primary documents. Effort figures are estimates unless marked tested.

Ranking runs by impact, evidence strength, then effort, with conditional upgrades last. Substream split: skills-plugins 3 try and 8 watch; mcp-tools 6 try and 12 watch.

**Verdicts**
9 try · 20 watch · 29 skip

| # | Pick | Verdict | Why |
|---|---|---|---|
| 1 | Factorium MCP Supply Chain Check | try | Dependency advisories hide behind clean versions |
| 2 | whocanread | try | Offline map of agent reach |
| 3 | SessionDoctor 0.2.3 | try | Pinned scan of one setup folder |
| 4 | SkillTotal 1.56.0 | try | Pre-command hook publishes false positives |
| 5 | vercel-labs/skills v1.12.1 | try | Flagged installs prompt or block |
| 6 | Wake 0.11.4 | try | Read-only search over session history |
| 7 | Anthropic mcp-server-dev | try | Deployment shape before scaffolding |
| 8 | mcp-server-git 2026.12.25 | try | Warning: error messages quoted remote tokens |
| 9 | GitHub MCP Server 2.4.2 | try | Upgrade only, auto-merge held back |
| 10 | CanaryCell 1.0.1 | watch | Offline scanner, error rates unmeasured |
| 11 | SkillFoundry 0.5.0 | watch | Vault routing drops on unseen tasks |
| 12 | agent-readiness-mcp 0.1.8 | watch | Readiness score is an unmeasured proxy |
| 13 | SkillSentry | watch | Mechanical fixes, MCP unpublished |
| 14 | Mario Radar | watch | Breach alerts, precision unmeasured |
| 15 | Spring Tools 5.5 | watch | Spring work decides the fit |
| 16 | claude-mem v17.20.1 | watch | Redaction and standing rules, use unconfirmed |
| 17 | pdfctx | watch | Local retrieval, author-run results |
| 18 | get-mcp-found | watch | Discovery testing on single runs |
| 19 | openai/mcpfs | watch | Servers as files, demo status |
| 20 | skillhook 0.31.2 | watch | Warning: bypass-permissions default |
| 21 | MonkeyTest beta | watch | QA proof, unpinned beta channel |
| 22 | Haltwing 0.2.1 | watch | MCP firewall, days old |
| 23 | Engrava MCP 0.8.2 | watch | Warning: stores preferences unasked |
| 24 | Dify plugin 1.21.1 | watch | Beta builder needs a workspace |
| 25 | tree-sitting 0.10.5 | watch | AST index with bundled binaries |
| 26 | Automata v1.11.0 | watch | Scoped tokens, real accounts attached |
| 27 | OSV-Scanner-MCP 0.27.6 | watch | Coverage reporting, binary download attached |
| 28 | RemoteArc | watch | Warning: pairing enables editing and commands |
| 29 | Production Readiness Inspector | watch | Static checks behind a closed wheel |

## Check the tree, then the reach

1. [Factorium MCP Supply Chain Check](https://factorium.network/mcp-check) separates exact-version advisories from dependency-tree advisories before an npm MCP install. Its 2026-12-26 snapshot found 0 of 100 popular packages flagged at the exact version and 45 of 100 flagged in the tree. Sandbox verification checked three signed row attestations across clean, dependency-advisory, and deprecated categories; all three signatures were valid, one run each, with tool output checked against the snapshot rows.

Factorium operates the marketplace and the check, so signatures prove snapshot integrity, not independence or package safety. The snapshot also counted 63 of 100 with SLSA provenance, 5 with install scripts, and 7 deprecated. Look up the exact package row before installing, and treat a clean row as one input beside source and permission review.

**Verdict: try first, 1. Factorium MCP Supply Chain Check** · Effort: 5 min · Evidence: primary page, sandbox-tested

2. [whocanread](https://github.com/stas4000/whocanread) maps declared MCP reach across nine named agents and apps from one offline Python file. A sandbox run classified 3 of 3 synthetic servers as planted: email, files, and none. Run `python3 whocanread.py --root ~/code` after inspecting the executed code in the single file, and read the reach categories before adding another server.

Declared configuration is not runtime behaviour, and keyword rules over-flag by the project's own account. Its author-run registry sort flagged 1,937 of 35,606 servers for email, calendar, or messages, against 1,049 from a model comparison dated 2026-09-24. Skip the optional external-model mode; the offline report carries the value.

**Verdict: try, 2. whocanread** · Effort: 15 min · Evidence: repo, sandbox-tested

3. [SessionDoctor 0.2.3](https://github.com/sessiondoctor/doctor) audits one setup folder for unpinned launches, inline secrets, wildcard permissions, and hidden Unicode. A sandbox run produced 5 findings across 3 synthetic files and caught all 3 planted core faults. It missed planted outbound wording, and every report repeats what was not checked.

Run the pinned command `npx -y @sessiondoctor/sessiondoctor@0.2.3 <dir> --json` against a copied setup folder first. The PolyForm Shield licence bars building a competing product, and the release remains pre-release. Keep it beside whocanread instead of replacing the reach map, and not as proof that a setup is safe.

**Verdict: try, 3. SessionDoctor 0.2.3** · Effort: 15 min · Evidence: repo, sandbox-tested

## Gates now fire before execution

4. [SkillTotal 1.56.0](https://github.com/pezhik/skilltotal) checks named npm, pip, plugin, skill, and MCP installs in a Claude Code hook before commands run. Its registry scan with engine 1.41.0 covered 42,578 of 47,860 components in December 2026. Hand-reading 65 flagged components found 23 real cases and 42 false positives kept flagged.

That false-positive count is the reason to rank it over score-only scanners, and also the operating cost. The maintainer corpus holds 512 malicious and 432 benign cases, regenerated per release, so perfect corpus scores prove regression control, not field accuracy. Set `SKILLTOTAL_OSV=0` where package names must stay local, and expect waiver work; the executed code path was read in primary documents, not run.

**Verdict: try, 4. SkillTotal 1.56.0** · Effort: 1 hour · Evidence: repo

5. [vercel-labs/skills v1.12.1](https://github.com/vercel-labs/skills/releases/tag/v1.12.1) adds a risk-tier audit gate inside the skills installer itself. Interactive prompts default to No on flagged skills across add, update, and use. Non-interactive and host-agent runs warn on medium and high risk and block critical findings unless a bypass flag is passed.

Upgrade, then remove bypass habits from agent instructions and scripts. Lockfile installs skip audits, and release notes do not measure audit quality. Version 1.12.2 followed with copy-mode and parser fixes, so the gate aged through a patch cycle within the week; the executed code path rests on release notes, not a run.

**Verdict: try, 5. vercel-labs/skills v1.12.1** · Effort: 15 min · Evidence: primary changelog

## Recall and building, with conditions

6. [Wake 0.11.4](https://github.com/iAmCorey/Wake) searches past agent sessions locally through five read-only MCP tools and a session-start plugin hook. A sandbox run indexed one synthetic session, found both planted messages by search, returned no match for an absent term, and listed read-only tools. Real-history quality remains untested.

macOS comes first, with Linux and Windows marked experimental, and the index stays fresh only while the app runs or after refresh. Transcripts returned to a host agent may still travel to that agent's model provider. Try it instead of re-explaining past work where that cost beats another local index.

**Verdict: try, 6. Wake 0.11.4** · Effort: 15 min · Evidence: repo, sandbox-tested

7. [Anthropic mcp-server-dev](https://github.com/anthropics/claude-plugins-official/tree/main/plugins/mcp-server-dev) carries three official skills for choosing, building, and packaging MCP servers. The lead skill asks deployment questions before scaffolding: remote HTTP, MCPB bundle, or local stdio, then tool-design pattern. Reference files cover auth, tool descriptions, widget templates, manifests, and security hardening.

Desk evaluation ran five scenarios through its five questions and each landed on a documented path; no hosting-cost question appeared. The plugin was not installed or executed, and skill descriptions remain executable instructions to read before enabling. Reach for it at server-design time, not as a daily driver.

**Verdict: try, 7. Anthropic mcp-server-dev** · Effort: 15 min · Evidence: repo

## Conditional upgrades carry the warnings

8. [mcp-server-git 2026.12.25](https://github.com/modelcontextprotocol/servers/releases/tag/v2.9.0) fixes a second credential leak in the reference git MCP server, one week after the previous fix. Versions through 2026.12.18 could quote a remote URL token from git error messages to the model. The fix redacts every error message and withholds text after query or fragment URLs.

Switch to 2026.12.25 and check the installed version directly; date-versioned packages may not surface an upgrade offer. Running neither the git nor filesystem reference server makes this a skip. Against the current install, running either one makes version checking the first task, before any new extension; tool output handling is the vetted surface here.

**Verdict: try, 8. mcp-server-git 2026.12.25** · Effort: 5 min · Evidence: primary changelog

9. [GitHub MCP Server 2.4.2](https://github.com/github/github-mcp-server/releases/tag/v2.4.2) adds blame without Insiders mode and field selection for Dependabot, code-scanning, and secret-scanning alerts. Version 2.4.1 added code-quality findings and a pull-request auto-merge tool days earlier. Upgrade where the server already runs; a fresh install needs a separate case.

Auto-merge acts on pull-request state, so its tool description and repository arguments form the tamper surface. Enable that tool deliberately, with narrow repository scope, or leave it off. Alert field selection can also hide fields when chosen badly.

**Verdict: try, 9. GitHub MCP Server 2.4.2** · Effort: 15 min · Evidence: primary changelog

## Defaults decide the watch tail

| Pick | Verdict | Effort | Evidence | Promotion trigger |
|---|---|---|---|---|
| 10. [CanaryCell 1.0.1](https://pypi.org/project/canarycell/) | watch | 15 min | primary page | Attested release plus measured catch and false-positive rates |
| 11. [SkillFoundry 0.5.0](https://pypi.org/project/skillfoundry/0.5.0/) | watch | commitment | primary page | Independent routing result, or bounded demo with misses counted |
| 12. [agent-readiness-mcp 0.1.8](https://github.com/alipajand/agent-readiness-action) | watch | 15 min | repo | Hand-checked audit, or score predicts fewer agent failures |
| 13. [SkillSentry](https://github.com/RakTikoo/skillsentry) | watch | 15 min | repo | Published MCP release, or user prove-or-kill results |
| 14. [Mario Radar](https://github.com/SimplibotAI/mario-plugin) | watch | 15 min | repo | Measured alert precision on real breaches |
| 15. [Spring Tools 5.5](https://spring.io/blog/2026/12/17/spring-tools-for-all-your-agents) | watch | 15 min | vendor | A Spring Boot project enters the setup |
| 16. [claude-mem v17.20.1](https://github.com/thedotmack/claude-mem/releases/tag/v17.20.1) | watch | 15 min | primary changelog | Confirmed use, then redaction and false-match tests |
| 17. [pdfctx](https://github.com/StanislavV01/pdfctx) | watch | 15 min | repo | Sandbox run counting wrong answers and citations |
| 18. [get-mcp-found](https://github.com/ChrisWu132/get-mcp-found) | watch | 15 min | repo | Repeated independent trials, or a server to publish |
| 19. [openai/mcpfs](https://github.com/openai/mcpfs) | watch | 1 hour | repo | Release binaries, or a catalog-token problem to solve |
| 20. [skillhook 0.31.2](https://github.com/MeterApp/skillhook) | watch | 1 hour | repo | Narrowed permission default or independent security review |
| 21. [MonkeyTest beta](https://github.com/monkeytestai/monkeytester) | watch | 1 hour | repo | Stable pinned MCP release, then fixture test |
| 22. [Haltwing 0.2.1](https://github.com/Haltwing/haltwing) | watch | 1 hour | repo | Independent review or adoption, then scan-only test |
| 23. [Engrava MCP 0.8.2](https://github.com/sovantica/engrava-mcp) | watch | 15 min | repo | Proactive storing off by default, credential check shipped |
| 24. [Dify plugin 1.21.1](https://github.com/langgenius/dify/releases/tag/1.21.1) | watch | 1 hour | primary changelog | Plugin leaves beta, or a Dify workspace exists |
| 25. [tree-sitting 0.10.5](https://github.com/oaustegard/claude-skills) | watch | 15 min | repo | Sandboxed symbol answers beat grep on a known repo |
| 26. [Automata v1.11.0](https://github.com/ju-li/automata-mcp) | watch | 1 hour | repo | Independent security review, or scoped read-only trial |
| 27. [OSV-Scanner-MCP 0.27.6](https://github.com/tedorigawa001/OSV-Scanner-MCP) | watch | 15 min | repo | Sandboxed scan of a lockfile with known advisory |
| 28. [RemoteArc](https://github.com/Remote-Arc/remote-arc) | watch | 1 hour | repo | Security review, pairing keeps editing off until chosen |
| 29. [Production Readiness Inspector](https://github.com/SameagolStudios/production-readiness-inspector-examples) | watch | 15 min | repo | Checker source, independent review, or real adoption |

## What the week changed

Install checks moved earlier and wider within seven days. The installer prompts, a hook intercepts commands, a snapshot exposes dependency advisories, and two offline audits map reach and setup hygiene. Instructions, packages, permissions, and runtime behaviour still need separate checks.

Memory tools split on consent. Wake searches history read-only, while claude-mem added secret redaction, standing rules, and maintenance releases through v17.20.9. Engrava moved the other way by storing preferences unasked, and that default alone kept it on watch.

Substream counts favour mcp-tools, 6 try and 12 watch against 3 try and 8 watch for skills-plugins. One week does not meet a promotion pattern; three consecutive weeks at this volume would reopen the split question. Social listicles supplied volume without a single ranked pick.

## Aged well, aged badly

The install-gate direction aged well. SkillSpector ranked first last week as a scanner; this week the gate moved into the installer and ahead of the install command. GitHub code-quality findings also aged well, moving from watch to a shipped tool in version 2.4.1.

The reference-server patch aged badly as a finished job. Version 2.9.0 fixed a git credential leak, then 2026.12.25 fixed another path quoting tokens through error messages. Find-skills improved without settling the question: audit quality and bypass holes remain unmeasured.

## Left out, by name

- [WarpCloud MCP](https://serverdex.io/server/co-warpcloud-warpcloud): hosted personal cloud, no coding-stack fit shown.
- [StructMint Automation](https://hol.org/registry/plugins/structmint%2Fstructmint-automation): spend-capped B2B utilities, outside the coding stack.
- [Skills-over-MCP GA reposts](https://www.threads.com/@toris.kr/post/DhLgbtYjKo-): recycled announcement, no new installable.
- [Sysdig CLI Scanner MCP Mode](https://www.sysdig.com/blog/introducing-sysdigs-cli-scanner-mcp-mode): verified fix loop, paid token required.
- [AgentMemory MCP](https://serverdex.io/server/io-github-rohitg00-agentmemory): crowded memory theme, secret required, no delta.
- [Viam robot MCP](https://vqv.me/s/1w2sQ/): robot hardware, outside the coding stack.
- [shwetacreates install map](https://www.instagram.com/p/DhJHksdDO8s/): listicle carousel, no single installable.
- [sharp-search](https://github.com/Belluxx/sharp-search): bot-check bypass positioning, answer quality unmeasured.
- [anomalyco/browse](https://github.com/anomalyco/browse): real tabs and logins, surface too broad.
- [mirabase](https://github.com/mirabase/mirabase): context compiler overlap, author token claims.
- [Aarish Khan install list](https://www.facebook.com/Aariiishkhan/posts/pfbid031C9zYfHet6B1ZM4LHvUUzipH4iFuaDSRdohgsLk1pEonzVu2wpQE7MpK1tstCywel): infographic listicle, no new installable.
- [Saad Toor plugins carousel](https://www.facebook.com/saadtoorx/posts/pfbid02Jncjp5i8g97QhxKtuEsyBq1Axxiskg5dNXRMk23rB27RYZ91CbALYzAYmRu3hsQzl): 50-item listicle, no new installable.
- [PostHog TasteLab](https://github.com/PostHog/tastelab): UI calibration belongs with design craft.
- [Probably plugin](https://docs.probably.co/plugin): marketing skills, remote spend-capable MCP.
- [WebLatexMCP](https://github.com/elias-ramzi/WebLatexMCP): Overleaf paper workflow, no matching need shown.
- [DEV.HARIS1 install list](https://www.instagram.com/p/DhScV5vDLpL/): 100-item listicle, no new installable.
- [boxfor.ai](https://github.com/boxforai/boxfor): no-signup agent hosting, trust surface without need.
- [svgdiagram](https://github.com/tonyzedginidze/svgdiagram): diagram templates belong with design craft.
- [AgentPhone](https://github.com/AgentPhone-AI/skills): calls and SMS add spend and consent risk.
- [Craftlouder install list](https://www.instagram.com/p/DhUp59SAPAm/): listicle, no single new installable.
- [chromo Page Designer](https://github.com/joesteinkamp/chromo-chrome-page-designer): visual editor belongs with design craft.
- [Skill Vault listicle](https://www.facebook.com/permalink.php?story_fbid=pfbid02eq3sFkPTvRHZJRKTZw1w922nHaEH5Ztba9zxGb954o39UJF6C4AFEbxu6P6QrNGWl&id=61595469080724): free-tools list, no new installable.
- [tech.with.sas carousel](https://www.instagram.com/p/DhXxErzJRO3/): MCP explainer, no new installable.
- [agent-lens](https://github.com/faithfulalabi/agent-lens): transcript archive overlaps Wake and session tooling.
- [MCP Dock](https://github.com/folay-git/mcp-dock): unsigned builds, source outside public repo.
- [10 GitHub repos reel](https://www.instagram.com/reel/Dhb-9uwuSHA/): repo listicle, no new installable.
- [StartCrate carousel](https://www.instagram.com/p/DhasGaUofEk/): catalog listicle, already covered earlier.
- vercel-labs/skills v1.12.2: copy-mode and parser fixes only.
- claude-mem v17.17.0: year-in-review invitation, no capability delta.

**Method and evidence**

Checked 21-27 December across primary changelogs, repos, registry pages, and sandbox runs. Four tries were executed on synthetic fixtures or signed snapshot rows; five rest on primary documents without execution. Scanner quality in the wild bounds every gate verdict, and a measured false-positive rate on real installs would reorder ranks 4 and 5.

## Next threads with named triggers

- Factorium snapshot refresh: counts move, or exact-version advisories appear, by the 2027-01-03 revisit.
- SkillTotal in a real setup: waiver rate on ordinary installs decides whether the hook stays.
- Haltwing and Automata: independent security review promotes either from watch to a scan-only test.
- claude-mem use confirmed: redaction with a fake key and standing-rule false matches become testable.
- Reference servers: another security release, or date-versioned installs still missing 2026.12.25.

Run whocanread on the current setup first; the reach map shows which servers deserve the next audit.
