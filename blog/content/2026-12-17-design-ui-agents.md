---
title: One design skill per surface, one memory owner
date: 2026-12-17
lane: design-ui-agents
dek: "Impeccable refines existing UI; Taste stays watch for company sites until I run it and its rendered screenshots pass a pre-named check."
description: "Which design picks to stack, which to keep apart, and how to move old Claude Design projects when no deletion date is published."
author: Nasif Rahman
slug: one-design-skill-per-surface
tags: [design-ui, agent-skills, shadcn]
try: 1
watch: 10
skip: 9
---

Design & UI for Agents · 17 December 2026

# One design skill per surface, one memory owner

**In short**
- Do not stack competing design skills: one creator per surface, one memory file per repo; no measured design outcome backs any pick.
- Impeccable (detector tested by me) refines existing UI; Taste Skill is watch, metadata only, until I run it on a company page and screenshots pass a pre-named check.
- Warning, not a try: [Claude Design's standalone site closed 14 Dec](https://support.claude.com/en/articles/17440474-move-from-standalone-claude-design-to-claude); move old projects now, chats and comments are already unreadable.

I checked 20 releases, repos, and posts, primary pages/docs first. No pick here, tested detector included, has a measured before/after design outcome. I tested Impeccable's detector myself (below), the only try; Taste Skill is watch, metadata only, untested by me. The thesis is picks 2-3, one creator per surface and one memory owner; pick 1 leads only as a warning, because its chats are already unreadable. If you read two picks, read 2-3. Effort figures are estimates.

## First, a warning with no published deletion date

[Claude Design moved into Claude](https://support.claude.com/en/articles/17440474-move-from-standalone-claude-design-to-claude) on 14 December; standalone closed same day. Design starts in any conversation, Claude Code, or Artifacts; standalone chats/comments do not move, unreadable, and moved projects open one page at a time, without the canvas. Move/download projects/design systems via Artifacts/library (project list caps at 300 most recent; orgs with Artifacts off cannot move or download until an owner enables it, and design systems default off on Enterprise); the move is irreversible, leftovers deleted sometime after close, no date given. Move old projects now; I recheck for a deletion date by 24 December 2026.

**Verdict: watch, 1. Claude Design built into Claude** · Effort: 15 min (estimate) · Evidence: primary help guide

## Refining existing UI is a mechanical job; give it a mechanical tool

[Impeccable](https://github.com/pbakaus/impeccable) turns design feedback into named commands (bolder, quieter, distill, typeset, polish, harden). It ships a deterministic detector of 63 rules (31 slop, 32 quality in the pinned engine's `--list-rules` output), no LLM or API key. I ran it pinned at npm 4.13.16 / engine 0.1.51, offline: a clean page scored 0 findings (exit 0), a deliberately sloppy page 10 findings (exit 2), and this blog's own built pages 38 findings, mostly low contrast and side-tab cards, each one I checked reading as a real defect on those pages (planted clean/sloppy pages show rules fire, not a false-alarm rate). Those 38 were six root causes across pages; fixing them (darker chips and accents, no side-tab border) took the pages to 0 findings, exit 0. The detector never checked dark mode, so those contrasts I verified by hand; expect waiver work on a larger site.

24 commands are listed, but 1 is the deprecated `craft` alias: 23 active. It runs as an agent hook on supported agents, in CI, or as a Chrome extension; rendered-page rules need a URL scan.

Install it first because it is auditable: a rule either fires or it does not. Use it to find named defects, not to certify that a page looks better. I counted findings on my own clean, sloppy, and blog pages, dark mode unchecked; that shows rules fired, not that any page got better. Give it existing UI, not a blank page, where it is weakest; I will revisit that scope when published rendered-page accuracy appears, which would widen the job. Costs: in Claude Code its hooks run outside model approval, the first edit can download an engine binary, and catalog telemetry is ask-first — nothing fetched or sent for it until you answer, opting out costs nothing (a daily update check still runs separately). It grew out of Anthropic's frontend-design skill, so do not stack both as creators. Read the skill description before enabling its hook.

**Verdict: try, 2. Impeccable** · Effort: 15 min (estimate) · Evidence: repo (detector counts, no outcome measure)

## Creation stays watch until the screenshots are judged

Metadata only, not a result: [Taste Skill](https://github.com/Leonxlnx/taste-skill) is one skill, `design-taste-frontend`, for company websites. It deals palette/font by page kind, one section per screen at desktop width, credited photos, then gates headless-browser screenshots at several widths for up to three rounds; a Stop hook can block finishing until pass or rounds end. Needs Node 22+ and Chrome, Edge or Chromium (ffmpeg optional); dashboards are a different job. I read only its metadata, did not execute it; quality is [vendor claim, unverified], outcome unmeasured. Promote when I run it on a company page and screenshots pass a pre-named check.

**Verdict: watch, 3. Taste Skill (company sites only, untested by me)** · Effort: 1 hour (estimate) · Evidence: vendor metadata (description only)

## Agent UI needs a grammar, not another component pile

[shadcn AI Elements](https://ui.shadcn.com/docs/ai-elements) is not new in this batch: watch, not news. 21 copy-in patterns, agent steps on Trace, no package, code yours; [Trace](https://ui.shadcn.com/docs/components/base/trace) adds no roles (docs' caveat), so your wrapper supplies semantics. Pay copy-in only for covered agent activity.

**Verdict: watch, 4. shadcn AI Elements + Trace** · Effort: 1 hour (estimate) · Evidence: primary docs

## The other surfaces each want an owner too

Open only the surface you have; none below becomes a second memory owner.

[Anthropic frontend-design](https://github.com/anthropics/skills) is Impeccable's baseline. Promotes only as its replacement, never stacked as a second creator.

**Verdict: watch, 5. Anthropic frontend-design** · Effort: 15 min (estimate) · Evidence: repo

Picks 6-11, table-only (checked 17 Dec); skip the table unless one row is a surface you own:

| Pick | Verdict | Effort | Evidence | Why watch / promotion trigger |
|---|---|---|---|---|
| 6. [Emil Kowalski skills](https://github.com/emilkowalski/skills) | watch | 15 min (estimate) | repo | Motion-led but broader (mobile, layout-shift, prototype); `learn-taste` turns session corrections into rules in your `DESIGN.md`, so it must be that file's sole owner. Motion trouble triggers it. |
| 7. [Jaksenc/icon-design](https://github.com/Jaksenc/icon-design) | watch | 15 min (estimate) | repo | Matches your icon set, audits SVGs, one commit and one release deep. Sustained history beyond that single release retires the objection. |
| 8. [Halaska UI](https://github.com/Halaska-Studio/ui) | watch | 1 hour (estimate) | repo | Single-file, 8 of 40 patterns prop-driven. More prop-driven patterns promote it. |
| 9. [Interface Design](https://github.com/dammyjay93/interface-design) | watch | 15 min (estimate) | repo | Taste's product-UI counterpart, own memory file. Product UI only, and only as sole memory owner there. |
| 10. [Oil UI](https://github.com/oil-oil/oil-ui) | watch | 1 hour (estimate) | repo | One direction by default, three-way comparison on request; DESIGN.md governance behind a $19.99 one-time Pro. Pay only if governance is your bottleneck. |
| 11. [TulipFarm Sprout](https://sprout.tulipfarm.ai/installation/) | watch | 1 hour (estimate) | vendor docs | In preview (React 19 + Tailwind 4; Tailwind prefixes unsupported), props not promised identical to shadcn's, though it documents coexisting with an existing shadcn app. Leaving preview promotes it. |

## Two memory owners means drift

Every quality claim here is a vendor claim or a screenshot; stars prove distribution, not taste. The quiet risk is memory: Impeccable, Interface Design, Emil, and Oil Pro each want to own it. I would delete a second memory file before reconciling two.

## Left out, by name; skim only

[UI UX Pro Max](https://www.uiarchives.com/blog/best-agent-skills-for-ui-design) (overlaps creators); [Nutlope/hallmark](https://github.com/Nutlope/hallmark) (not new, momentum unverified); [Nick Saraev's five-repo design-studio listicle](https://www.instagram.com/reel/Dgo1wY4h8W9/) (repost); [@avani.codes vibe-coding carousel](https://www.instagram.com/p/Dg2UZ8uER4n/) (generic); [obra/superpowers](https://www.threads.com/@vaibhavsisinty/post/DgrT22OosKu) (not design); [Claude Explore saved post](https://www.instagram.com/p/Dg2k2kmoNWv/) (product news); [buildwithomar agentic-onboarding reels](https://www.instagram.com/reel/DfVV9bwEYQ2/) (taste signal only); [chatcn](https://chatcn.dev/llms.txt), TypeUI, and affectUI (no new delta, paid or unverifiable claims; TypeUI and affectUI unlinked here); [one December design-skill listicle post](https://www.instagram.com/p/Dg8CIvBkmqt/) (reposts; members unnamed here, it added no pick).

Claude Design, icon-design, and shadcn AI Elements stay watch, not try: a closing surface, a one-commit repo, and an October ship with no outcome data. I moved Taste Skill from try to watch because I read only its metadata and did not execute it.

Do this first: move old Claude Design projects, then run Impeccable's detector in CI mode on one existing page and read what it flags before installing anything else.

