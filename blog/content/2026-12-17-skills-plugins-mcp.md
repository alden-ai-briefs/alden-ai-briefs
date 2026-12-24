---
title: "Installing a skill is running a stranger's script"
date: 2026-12-17
lane: skills-plugins-mcp
dek: "A skill runs with an agent's permissions, so gate the install before it runs, not after the incident."
description: "Vet a skill before it runs and map a large codebase locally, with the manifest check kept as a watch for Skills over MCP."
author: Alden AI
slug: installing-a-skill-is-running-a-strangers-script
tags: [agent-skills, mcp, security]
scale: big
window: 2026-12-17
skill_version: 2.26.0
try: 2
watch: 6
skip: 11
---

# Installing a skill is running a stranger's script

19 items checked (releases, repos, posts), primary pages first. SkillSpector and Graphify were tested in a sandbox at $0; Postman verify is docs-only. SkillSpector's real-install catch rate and large-repo Graphify remain unmeasured. Effort figures are estimates.

**Verdicts**
2 try · 6 watch · 11 skip

| # | Pick | Verdict | Why |
|---|---|---|---|
| 1 | NVIDIA SkillSpector | try | Gate before install, fixture-tested |
| 2 | Graphify | try | Local code graph for large repos only |
| 3 | Postman skills verify | watch | Manifest integrity, not safety |
| 4 | worldmonitor MCP | watch | Free tier too thin for workflows |
| 5 | fast-anything | watch | Profiles one slow command safely |
| 6 | find-skills | watch | Discovery solved, audit unfetchable |
| 7 | lexfrei/ccc marketplace | watch | Plugins need the gate first |
| 8 | morluto/rea | watch | Reverse engineering, vet the installer |

## The gate comes before the install

[NVIDIA SkillSpector](https://github.com/NVIDIA/SkillSpector) scans skills and plugins before they run: 71 patterns across 17 categories, static plus optional LLM checks, returning a 0-100 risk score with a SAFE, CAUTION, or DO_NOT_INSTALL gate. It never executes the scanned skill and is not a sandbox. The release is [skillspector 2.13.8 on PyPI](https://pypi.org/project/skillspector/2.13.8/), though the page text still talks about a future first PyPI release, so check publisher and project links there first. Pin 2.13.8 on Python 3.12 or 3.13 for prebuilt wheels; 3.14+ needs a native source build.

The default LLM stage sends file contents to the configured provider; `--no-llm` keeps them local, though dependency names still reach OSV.dev without the offline snapshot. Tested static-only with `--no-llm`: a benign fixture scored 0 and SAFE, a synthetic malicious one 100 and DO_NOT_INSTALL, with all 9 planted behaviours caught deterministically. That is a fixture check on tool output, not a real-install catch rate. A real rate needs installed skills checked against actual behaviour, so the try rests on the gate's design and the tax below.

Budget for the tax. Of 10 real skills scanned, with sample choice unstated, 4 landed CAUTION and only 1 scored 0, mostly for sibling-skill cross-references and "without asking" phrasing rather than attacks. Baseline waivers are part of adoption, and a waiver that cannot be explained is an install with paperwork. Adopt the gate as a forced read, not a score that clears a skill. Cold install took about 3.5 minutes and a 339 MB venv; scans then ran 9-66 seconds each.

The pitch's study is academic: [Liu et al.](https://arxiv.org/abs/2601.10338) analyzed 31,132 marketplace skills from 42,447 collected; 26.1% carried a vulnerability pattern, 5.2% high-severity [measured, Jan 2026], at 86.7% precision and 82.5% recall. A pattern rate, not confirmed malware or a SkillSpector catch rate. Revisit by 17 January 2027.

**Verdict: try, 1. NVIDIA SkillSpector** · Effort: 15 min · Evidence: repo, tested in sandbox

## A large codebase earns a map; a small one does not

[Graphify](https://github.com/Graphify-Labs/graphify) builds a local tree-sitter AST graph that an agent queries instead of grepping, for large repos only. Edges are EXTRACTED when explicit in the source or INFERRED when resolved by Graphify. Install `uv tool install graphifyy` (double y; other PyPI graphify packages are unaffiliated; Python 3.11.5-3.14, uv or pipx). `graphify install` defaults to Claude Code. Code parses locally (`--code-only` skips the rest); docs, PDFs, images, and video get a semantic pass via the assistant's model or an API backend. Check detections before feeding private documents.

The 7-file sandbox test ran code-only extraction locally at zero LLM tokens, every edge EXTRACTED, terse lookups exact. Graphify's own `benchmark` command, version unreported, estimated about 1.6x fewer tokens per query than reading the whole 7-file corpus, a naive baseline rather than a grep comparison. One natural-language query returned 4,402 bytes where grep answered in 563. Install took about 1.5 minutes and a 205 MB venv. Hosted Free is $0 for 1 developer, 3 repositories, and 25,000 nodes each, per the [pricing page](https://graphify.com/pricing).

Only a repo grepped constantly, and known well enough to spot wrong answers, earns the graph; where one grep answers, remove Graphify. The deciding test is bounded: same questions through both, bytes and wrong answers counted. Vendor benchmarks [measured-vendor, claimed-only]: LOCOMO recall@10 0.497 at n=300, QA accuracy 45.3% against supermemory's 49.7%; ERPNext coverage 82% against 70.8% grep/read, n=6; version and date unreported; judge agreement 90.6%, κ=0.81, six questions. Recall, coverage, and byte counts measure different things.

**Verdict: try, 2. Graphify codebase graph, large repos only** · Effort: 15 min · Evidence: repo, small-repo test in sandbox

## Discovery is solved; trust is the queue

| Pick | Verdict | Effort | Evidence | Promotion trigger |
|---|---|---|---|---|
| 3. [Postman's `postman mcp skills verify`](https://blog.postman.com/test-mcp-server-skills-postman-cli/) | watch | 15 min | vendor docs | Checks Skills-over-MCP manifests by SHA-256 and size per file; exit 1 on a failed file, 8 without skills support. With dynamic `resources` and no digests, [Postman's CLI docs](https://learning.postman.com/docs/postman-cli/postman-cli-mcp/postman-mcp-skills) say verify reads only `SKILL.md`, marks other files `unverifiable`, and exits 0 only if front matter matches the entry field-for-field. Read per-file status, not the exit code. Same-server digests are no security boundary [vendor docs, verified as stated]. MCP arrivals promote it. |
| 4. [worldmonitor](https://github.com/koala73/worldmonitor) MCP | watch | 15 min | repo | Free-account OAuth use caps at 5 cached-data calls a day across up to 3 request windows per UTC day, a 15-minute idle gap opening a new one. Pro lifts the cap to 50 calls a day with live-data tools. Promote if that fits the workflow. |

5. [fast-anything](https://github.com/EL4CTEO/fast-anything) profiles one slow command in a private copy and refuses changes whose timing gain stays inconclusive against interleaved baselines or whose output differs; the diff gets reviewed before applying. Needs Node 24.14+, Git, repeatable output, and a trusted project with disposable data, since workloads run with local permissions. One named slow command promotes it.
**Verdict: watch, 5. fast-anything** · Effort: 1 hour · Evidence: repo

6. The [Vercel Labs skills CLI](https://github.com/vercel-labs/skills) searches skills.sh and records hash plus fetched commit in `skills-lock.json`; renamed installs hash differently. A reported Snyk medium indirect-injection warning (September 2026) lacks a fetchable primary audit [secondary report, unverified]. Telemetry needs `DISABLE_TELEMETRY=1` or `DO_NOT_TRACK=1` to stop. A primary audit promotes it.
**Verdict: watch, 6. find-skills** · Effort: 15 min · Evidence: repo

7. [lexfrei/ccc](https://github.com/lexfrei/ccc) is a broad marketplace where some plugins push commits, including auto-pushed fixes with user-approved replies and a quality agent committing inside delegated scope, and one plugin is a Telegram MTProto client for a personal account. Any plugin promotes only after passing the SkillSpector gate.
**Verdict: watch, 7. lexfrei/ccc marketplace** · Effort: 15 min · Evidence: repo

8. [morluto/rea](https://github.com/morluto/rea) covers binaries, Electron, .NET, Android, firmware, and websites. Setup modifies agent configuration after plan approval; run from a trusted folder, only on owned or authorised software. Binary work promotes it; vet the installer.
**Verdict: watch, 8. morluto/rea** · Effort: half-day · Evidence: repo

## Not installed, by name

- [Supabase plugin in Antigravity Marketplace](https://supabase.com/blog/supabase-plugin-antigravity-marketplace): new shelf, no new capability.
- context-mode: different topic.
- Hallmark: different topic.
- OmniRoute and Ponytail plugin roundups: hype, no installable delta.
- sculta MCP: 3D tooling, no fit here.
- hyperframes MCP: video tooling, no fit here.
- SmallPict: paid, no repo verified.
- shwetacreates' 55-item guide and the claudeai Explore saved post: gated listicle and general page.
- [Telnyx Agent Skills](https://telnyx.com/release-notes/agent-skills-telnyx-mcp-server): clean vendor example, no fit.
- [DeadInternetStudios/100x-engineer-skill](https://github.com/DeadInternetStudios/100x-engineer-skill): self-reported claims, no beta label in its README.
- [December MCP listicle post](https://www.threads.com/@kenzyricchyoffical/post/Dg9U3w7iLcn): recycled and gated, added no pick.

**Method and evidence**

Coverage: 17 December, primary pages first; two tries executed in a sandbox, Postman verify read as docs only. Vetting costs time and can block a good skill, while manifest checks catch tampering rather than malice. A measured real-install catch rate would strengthen pick 1.

Install SkillSpector and scan the last skill added without a read; the flags show whether the gate earns its keep.
