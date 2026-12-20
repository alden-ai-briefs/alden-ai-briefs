---
title: "Skills moved into MCP; vetting did not"
date: 2026-12-20
lane: skills-plugins-mcp
dek: "Four days of extensions made one thing clear: instructions now travel with tools, and a digest cannot tell you whether to obey them."
description: "The first weekly ranking for extensions: the install gate to run, the patch your updater may hide, and the watches waiting on one trigger each."
author: Nasif Rahman
slug: skills-moved-into-mcp-vetting-did-not
tags: [mcp, agent-skills, security]
scale: weekly
window: 2026-12-17/2026-12-20
skill_version: 2.23.0
try: 5
watch: 14
skip: 26
---

Extensions: Skills, Plugins & MCP · week of 17-20 December 2026

# Skills moved into MCP; vetting did not

I checked 45 items across four days, 17-20 December. First week, so this is a baseline. Five picks are worth trying; I tested two myself in a sandbox.

**In short**
- Skills now arrive through MCP servers, so connecting a server can mean accepting instructions that change without a local diff.
- [NVIDIA SkillSpector](https://github.com/NVIDIA/SkillSpector) leads the ranking because every other pick this week raised the value of an install gate.
- Digests, receipts, and plan previews kept proving identity. None of them proved an instruction was safe to follow.

## Ranked tries, gate first

Ranked by impact, evidence, then effort. Conditional patches sit lower; they matter only if you run the thing.

1. [NVIDIA SkillSpector](https://github.com/NVIDIA/SkillSpector) scans a skill before it runs and returns a risk score with a SAFE, CAUTION, or DO_NOT_INSTALL gate. I ran version 2.13.8 static-only: a benign fixture scored 0/SAFE and a synthetic malicious one scored 100 with all 9 planted behaviours caught. That fixture check is not a real-install catch rate. The tax is real too. Of 10 real skills I scanned, with how that sample was chosen unstated, 4 landed CAUTION, mostly for cross-references and phrasing rather than attacks. Budget waivers or do not adopt it. Tool output from that pinned run is what I checked. Keep `--no-llm` on, and pin the version you vetted.

**Verdict: try first, 1. NVIDIA SkillSpector** · Effort: 15 min (estimate) · Evidence: repo

2. [Skills from MCP servers](https://code.claude.com/docs/en/changelog) are generally available in Claude Code 2.1.353, per Anthropic's changelog. Supporting files are read from the server as MCP resources. Use the feature, but re-read every connected server as an instruction source. I checked the registration metadata and docs, not executed code or tool output, so the first server skill you accept needs your own read.

**Verdict: try, 2. Skills from MCP servers** · Effort: 15 min (estimate) · Evidence: primary docs/changelog

3. [MCP reference servers v2.9.0](https://github.com/modelcontextprotocol/servers/releases/tag/v2.9.0) fixes a credential leak in `mcp-server-git` and a CPU denial-of-service in the filesystem server. The trap is the version number: package managers rank filesystem 2.5.0 below the older date versions, so a date-versioned install gets no upgrade offer. If you run either server, check the version yourself and install the fix explicitly; I checked the release notes, not executed code. If you run neither, skip it.

**Verdict: try, 3. MCP reference servers v2.9.0** · Effort: 5 min (estimate) · Evidence: primary docs/changelog

4. [MCP Python SDK v2.4.0](https://github.com/modelcontextprotocol/python-sdk/releases/tag/v2.4.0) adds provisional Agent Skills support, with downloaded file sizes and SHA-256 digests verified by the client. That proves you got the file the server listed, not that its instructions deserve obedience. Take it if you build a Python MCP server, wrap the provisional parts thinly, and check your interpreter: Python 3.10 installs quietly stay on 2.3.0. I checked release notes and registration metadata, not tool output.

**Verdict: try, 4. MCP Python SDK v2.4.0** · Effort: 15 min (estimate) · Evidence: primary docs/changelog

5. [Graphify](https://github.com/Graphify-Labs/graphify) builds a local code graph your agent queries instead of grepping. My small-repo test went the other way: one natural-language query returned 4,402 bytes where grep answered in 563. So this try is segment-scoped, and that segment is untested by me. Only a large repo you grep constantly earns the graph. Its vendor benchmarks are vendor-run; run your own questions through both first.

**Verdict: try, 5. Graphify, large repos only** · Effort: 15 min (estimate) · Evidence: repo

Substreams: `skills-plugins` two tries, five watches; `mcp-tools` three tries, nine watches. MCP did the moving.

## What changed in four days

Both ends of skills-over-MCP landed within a day: Claude Code generally available on 18 December, the Python SDK serving provisionally in v2.4.0. Postman's manifest verify suddenly had something real to verify.

Discovery kept outrunning trust. Three catalogs asked to be connected or consulted, each with a ranking, plan, or receipt. Finding a skill is solved. Running one safely is still your call.

## Aged well, aged badly

Four days is short, and you have not reported a test yet, so these are evidence changes, not outcomes. Postman's verify and SkillSpector aged well: server-supplied instructions need manifest checks and a gate more than folders did. Postman stays a watch; I have only read its docs.

Graphify aged badly as a general try. Grep won on a small repo, narrowing it to large repos, still untested there. find-skills held its watch because the reported Snyk warning remains unverified at the primary source.

## The watch tail is a trust queue

Fourteen watches, one trigger each. I moved Playwright MCP v0.0.88 from try to watch here; it patches existing users, it is not a new install.

| Pick | Verdict | Effort | Evidence | Promotion trigger |
|---|---|---|---|---|
| 6. [Postman `mcp skills verify`](https://blog.postman.com/test-mcp-server-skills-postman-cli/) | watch | 15 min (estimate) | vendor docs | You accept skills from an MCP server; read per-file status, not the exit code |
| 7. [Playwright MCP v0.0.88](https://github.com/microsoft/playwright-mcp/releases/tag/v0.0.88) | watch | 5 min (estimate) | primary docs/changelog | You already run it; then take the isolation and symlink fixes |
| 8. [MCP Toolbox v1.21.0](https://github.com/googleapis/mcp-toolbox/releases/tag/v1.21.0) | watch | 1 hour (estimate) | primary docs/changelog | You put a database behind MCP and need its allowlist pattern |
| 9. [GitHub list_code_quality_findings](https://blog.github.com/changelog/2026-12-17-list-github-code-quality-findings-with-the-github-mcp-server/) | watch | 5 min (estimate) | primary docs/changelog | A repo you use has Code Quality on a Team or Enterprise Cloud plan |
| 10. [Swift MCP SDK Tier 1](https://blog.modelcontextprotocol.io/posts/swift-sdk-tier-1/) | watch | 1 hour (estimate) | primary docs/changelog | You build MCP in Swift, or the Skills extension leaves Beta |
| 11. [find-skills](https://github.com/vercel-labs/skills) | watch | 15 min (estimate) | repo | A fetchable primary audit; primary evidence missing for the reported Snyk warning |
| 12. [skill-of-skills](https://github.com/the911fund/skill-of-skills) | watch | 15 min (estimate) | metadata (repo description) | Its ranking survives a spot-check against skills you know [claimed-only] |
| 13. [Agentic Awesome Skills](https://github.com/sickn33/agentic-awesome-skills) | watch | 1 hour (estimate) | repo | Apply and recovery leave experimental status |
| 14. [fast-anything](https://github.com/EL4CTEO/fast-anything) | watch | 1 hour (estimate) | repo | You name one slow command in a trusted project |
| 15. [lexfrei/ccc](https://github.com/lexfrei/ccc) | watch | 15 min (estimate) | repo | A single plugin passes your install gate first |
| 16. [morluto/rea](https://github.com/morluto/rea) | watch | half-day (estimate) | repo | You have binary or Electron work you are authorised to examine |
| 17. [worldmonitor MCP](https://github.com/koala73/worldmonitor) | watch | 15 min (estimate) | repo | Five cached calls a day fits the job, or Pro pricing does |
| 18. [ZeroGrep](https://github.com/yigitkucuk/zerogrep) | watch | unknown until docs checked | repo | An independent benchmark, or a free local mode without repo egress |
| 19. [Knolo](https://github.com/HiveForensics-AI/knolo-core) | watch | commitment | repo | You need to share a vetted knowledge pack between agents |

## Vetting time is the real price

None of the five tries asks for much money. They ask for reads: a CAUTION flag explained before waiving, a server skill reviewed before accepting, a version your updater will not check. Skip those reads and the tooling is decoration.

## Next week

Watch whether SkillSpector's CAUTION rate on your installs matches my small sample, and whether Graphify beats grep on a repo you grep all day. Note any server that starts shipping skills, and whether the SDK's provisional API survives its next minor.

One question for you: which of the five ranked tries would you actually run this week?

## Left out, by name

[Supabase plugin in Antigravity Marketplace](https://supabase.com/blog/supabase-plugin-antigravity-marketplace) (new shelf); context-mode (another topic); Hallmark (design topic); OmniRoute and Ponytail plugin roundups (hype); sculta MCP (3D); hyperframes MCP (video); SmallPict (paid, unverified); shwetacreates 55-item guide and claudeai Explore post (gated, general); [Telnyx Agent Skills](https://telnyx.com/release-notes/agent-skills-telnyx-mcp-server) (no fit); [100x-engineer-skill](https://github.com/DeadInternetStudios/100x-engineer-skill) (self-reported); December MCP listicle post (recycled); [goose v1.64.0](https://github.com/aaif-goose/goose/releases/tag/v1.64.0) (harness release); Claude Code v2.1.352 (harness release); [Space Radar skills](https://blog.spaceradar.ai/space-radar-ai-skills-claude-gemini-codex-copilot/) (astronomy); [Servosity msp-skills](https://github.com/Servosity/msp-skills) (MSP tools); Panzura Nexus MCP (enterprise files); Remocn (motion design); Cinetic v3 (motion design); synthesis-skills (unvetted bundle); 101 MCP Servers carousel (listicle); [Context7 MCP 4.9.15](https://github.com/upstash/context7/releases/tag/mcpb-v4.9.15) (patch only); Google Workspace MCP tools (productivity); Glazyr (vendor benchmark); Five free Claude Code plugins reel (recycled names); [MCPize skills](https://github.com/mcpize/mcpize-skills) (vendor funnel); [searchVIU SEO MCP](https://www.searchviu.com/en/seo-geo-mcp/) (out of stack).

Do this first: run SkillSpector on the last skill you added without reading it. That one scan tells you whether the gate earns its place.
