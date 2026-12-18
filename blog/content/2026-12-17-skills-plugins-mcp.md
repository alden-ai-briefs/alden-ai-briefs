---
title: "Installing a skill is running a stranger's script"
date: 2026-12-17
lane: skills-plugins-mcp
dek: "A skill runs with your agent's permissions, so gate the install before it runs, not after the incident."
description: "Vet a skill before it runs and map a large codebase locally, with the manifest check kept as a watch for Skills over MCP."
author: Nasif Rahman
slug: installing-a-skill-is-running-a-strangers-script
tags: [agent-skills, mcp, security]
try: 2
watch: 6
skip: 11
---

Skills, Plugins & MCP · 17 December 2026

# Installing a skill is running a stranger's script

**In short**
- Vet before install: a skill runs with your agent's permissions. SkillSpector can gate it; my catch check was a planted fixture, and 4 of 10 real skills I scanned (sample choice unstated) landed CAUTION.
- Graphify builds a local code graph; grep won my small-repo test, so try it only on a large repo you grep constantly — that segment is untested by me.
- find-skills finds, SkillSpector vets, Postman verify watches manifests: keep jobs separate.

I checked 19 releases, repos, and posts, primary pages first, testing SkillSpector and Graphify in a sandbox at $0; Postman verify is docs-only, on watch. What I cannot show you: SkillSpector's real-install catch rate and large-repo Graphify, both unmeasured here. Tries ranked; watches are trigger-only. Efforts are estimates.

## The gate comes before the install, not after the incident

[NVIDIA SkillSpector](https://github.com/NVIDIA/SkillSpector) scans skills and plugins before they run. 71 patterns across 17 categories, static plus optional LLM checks, returning a 0-100 risk score with a SAFE / CAUTION / DO_NOT_INSTALL gate. It never executes the scanned skill; not a sandbox. PyPI: [skillspector 2.13.8 on PyPI](https://pypi.org/project/skillspector/2.13.8/); its page text still talks about a future first PyPI release, so check publisher and project links there first. Pin 2.13.8, on Python 3.12 or 3.13 for prebuilt wheels (3.14+ needs a native source build).

Two costs first. The default LLM stage sends file contents to your configured provider; `--no-llm` keeps them local, though dependency names/versions still go to OSV.dev without the offline snapshot.

I ran 2.13.8 static-only (`--no-llm`): a benign fixture scored 0/SAFE, a synthetic malicious one 100/DO_NOT_INSTALL, all 9 planted behaviours caught deterministically — a fixture check, not a real-install catch rate; tool output from that run is what I checked. A real catch rate needs skills I actually installed, checked against what they do. Until that check exists, the try rests on the gate's design and the tax below, not on a proven catch rate.

Budget for the tax, with how the sample was chosen unstated here: of 10 real skills scanned, 4 landed CAUTION, only 1 scored 0, mostly for sibling-skill cross-references and "without asking", not attacks; baseline waivers are part of adoption. Read 4-of-10 as a warning that waivers were routine in that sample, not as the rate your installs will hit. Read a CAUTION flag before you waive it; a waiver you cannot explain is an install with paperwork. Adopt it as a gate that forces a read, not as a score that clears a skill. Cold install: about 3.5 minutes, 339 MB venv; then 9-66 seconds per scan. The pitch's study is academic, not NVIDIA's: [Liu et al.](https://arxiv.org/abs/2601.10338) analyzed 31,132 marketplace skills (42,447 collected); 26.1% carried a vulnerability pattern, 5.2% high-severity [measured, Jan 2026], by a detector the paper validates at 86.7% precision and 82.5% recall — a pattern rate, not confirmed malware, measuring the ecosystem, not SkillSpector's catch rate on your installs. I will revisit this verdict by 17 January 2027, or sooner if the README catches up with the PyPI release it currently lags.

**Verdict: try, 1. NVIDIA SkillSpector** · Effort: 15 min (estimate) · Evidence: repo

## A map of a large codebase beats a hundred greps; a small one does not

[Graphify](https://github.com/Graphify-Labs/graphify), for large repos only, builds a local tree-sitter AST graph your agent queries instead of grepping. Edges are EXTRACTED or INFERRED: explicit in the source versus resolved by graphify. Install is `uv tool install graphifyy` (double y; other graphify packages on PyPI are unaffiliated; needs Python 3.11.5–3.14 and uv or pipx), then `graphify install` (defaults to Claude Code; name another assistant explicitly). Code is parsed locally (`--code-only` skips the rest); docs, PDFs, images, and video get a semantic pass through your assistant's model or a configured API backend, so check detections before feeding it private documents.

My 7-file test: code-only extraction local, zero LLM tokens, every edge EXTRACTED, terse lookups exact; but Graphify's own `benchmark` command (version unreported) estimated about 1.6x fewer tokens per query than reading the whole 7-file corpus (its naive baseline, not a grep comparison), and one natural-language query returned 4,402 bytes where grep answered in 563. Install: about 1.5 minutes, 205 MB venv. Hosted Free is $0 for 1 developer, 3 repositories, 25,000 nodes each ([pricing](https://graphify.com/pricing)).

So the verdict is segment-scoped, large repos untested by me: only a repo you grep constantly, and know well enough to spot wrong answers, earns the graph; where one grep answers it, I would remove Graphify. Your deciding test is bounded: same questions through both, bytes and wrong answers counted; if grep wins there, the graph has not earned its place on that repo either. Vendor benchmarks (LOCOMO recall@10 0.497, n=300, but QA accuracy 45.3% against supermemory's 49.7% on the same table; ERPNext key-fact coverage 82% vs a grep/read baseline at 70.8%, n=6; version and date unreported) are vendor-run over vendor-chosen corpora, scored by a judge the vendor says agreed with a second judge 90.6% of the time (κ=0.81), that coverage on just six questions [measured-vendor, claimed-only]. Their recall/coverage and my byte counts measure different things; do not rank them against each other.

**Verdict: try, 2. Graphify codebase graph (large repos only; that segment untested by me)** · Effort: 15 min (estimate) · Evidence: repo

## Integrity checks and occasional lookups, by trigger

| Pick | Verdict | Effort | Evidence | Why watch / promotion trigger |
|---|---|---|---|---|
| 3. [Postman's `postman mcp skills verify`](https://blog.postman.com/test-mcp-server-skills-postman-cli/) | watch | 15 min (estimate) | vendor docs | Checks Skills-over-MCP manifests (SHA-256, size per file); exit 1 on a failed file, 8 without skills support. With dynamic `resources` (no digests), [Postman's CLI docs](https://learning.postman.com/docs/postman-cli/postman-cli-mcp/postman-mcp-skills) say verify reads only `SKILL.md`, marks the other files `unverifiable`, and exits 0 only if that front matter matches the entry field-for-field: read per-file status, not the exit code. Same-server digests are no security boundary; passing does not mean safe [vendor docs, verified as stated]. MCP arrivals promote it; hand installs get SkillSpector. |
| 4. [worldmonitor](https://github.com/koala73/worldmonitor) MCP | watch | 15 min (estimate) | repo | Free-account (OAuth) MCP use caps at 5 cached-data calls a day, across up to 3 request windows per UTC day (15-min idle opens a new one): fine for a look, thin for a workflow. Pro lifts it to 50 calls a day with live-data tools; promote if that fits. |

A manifest check proves integrity, not safety (checked 17 Dec).

## Discovery is solved; trust is the queue

The watches below solve finding and running; none replaces vetting.

**Slow command, trusted project?** [fast-anything](https://github.com/EL4CTEO/fast-anything) profiles one in a private copy and will not apply a change whose timing gain stays inconclusive against interleaved baselines or whose output differs; you review the diff before applying. Needs Node 24.14+ and Git, a command with repeatable output, and trusted projects with disposable data — workloads run with your permissions. One named slow command promotes it.

**Verdict: watch, 5. fast-anything** · Effort: 1 hour (estimate) · Evidence: repo

**Need discovery?** The [Vercel Labs skills CLI](https://github.com/vercel-labs/skills) (its find-skills skill included) searches skills.sh and, for project installs from git, records a content hash and the fetched commit in `skills-lock.json` (renamed installs hash differently from upstream). A Snyk medium indirect-injection warning is reported via mirrors (audited September 2026); the primary audit was unfetchable by me [secondary report, unverified]. Find with one tool, vet with another; CLI telemetry on unless `DISABLE_TELEMETRY=1` or `DO_NOT_TRACK=1` (which also stops its security-audit requests). A fetchable primary audit promotes it.

**Verdict: watch, 6. find-skills** · Effort: 15 min (estimate) · Evidence: repo

**Broad marketplace?** [lexfrei/ccc](https://github.com/lexfrei/ccc): some plugins push commits (auto-pushed fixes with user-approved replies; a quality agent that commits and pushes inside delegated scope) and one is a Telegram MTProto client for your account. Any plugin promotes only after passing the gate above.

**Verdict: watch, 7. lexfrei/ccc marketplace** · Effort: 15 min (estimate) · Evidence: repo

**Binary/Electron work?** [morluto/rea](https://github.com/morluto/rea), a large reverse-engineering tool (also .NET, Android, firmware, websites); setup backs up then modifies agent configuration after you approve its plan, run from a trusted folder outside the target project, and it is for software you own or are authorised to examine. Binary work promotes it; vet the installer first.

**Verdict: watch, 8. morluto/rea** · Effort: half-day (estimate) · Evidence: repo

## Installing is still not safe

Vetting costs time and can block a good skill; not vetting costs whatever a bad skill decides. Graphify's graph can go stale; manifest checks catch tampering, not malice.

## Not installed, by name; skim only

[Supabase plugin in Antigravity Marketplace](https://supabase.com/blog/supabase-plugin-antigravity-marketplace) (new shelf); context-mode (other topic); Hallmark (other topic); OmniRoute and Ponytail plugin roundups (hype, no installable delta); sculta MCP (3D); hyperframes MCP (video); SmallPict (paid, no repo verified); shwetacreates' 55-item guide and the claudeai Explore saved post (gated listicle, general page).

[Telnyx Agent Skills](https://telnyx.com/release-notes/agent-skills-telnyx-mcp-server) (clean vendor example, no fit); [DeadInternetStudios/100x-engineer-skill](https://github.com/DeadInternetStudios/100x-engineer-skill) (self-reported claims; no beta label found in its README); [One December MCP listicle post](https://www.threads.com/@kenzyricchyoffical/post/Dg9U3w7iLcn) (recycled, gated; members unnamed here, it added no pick).

Postman verify stays watch: vendor-docs-only, niche. Graphify's try narrowed to large repos (segment untested, grep won).

Do this first: install SkillSpector and scan the last skill you added without reading it. That tells you whether the gate earns its keep.

