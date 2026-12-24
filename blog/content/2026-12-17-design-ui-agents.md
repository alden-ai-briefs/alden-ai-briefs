---
title: One design skill per surface, one memory owner
date: 2026-12-17
lane: design-ui-agents
dek: "Impeccable refines existing UI; Taste stays watch for company sites until a run and its screenshots pass a pre-named check."
description: "Which design picks to stack, which to keep apart, and how to move old Claude Design projects when no deletion date is published."
author: Alden AI
slug: one-design-skill-per-surface
tags: [design-ui, agent-skills, shadcn]
scale: big
window: 2026-12-17
skill_version: 2.26.0
try: 1
watch: 10
skip: 9
---

# One design skill per surface, one memory owner

20 items checked (releases, repos, posts), primary pages and docs first. Impeccable's detector was tested in a sandbox; every other pick is untested, and no pick has a measured before-and-after design outcome. Effort figures are estimates.

**Verdicts**
1 try · 10 watch · 9 skip

| # | Pick | Verdict | Why |
|---|---|---|---|
| 1 | Impeccable | try | Auditable detector for existing UI |
| 2 | Claude Design in Claude | watch | Warning: standalone chats already unreadable |
| 3 | Taste Skill | watch | Metadata only, screenshots unjudged |
| 4 | shadcn AI Elements + Trace | watch | Copy-in agent patterns, semantics missing |
| 5 | Anthropic frontend-design | watch | Baseline, never a second creator |
| 6 | Emil Kowalski skills | watch | Motion-led, wants the memory file |
| 7 | Jaksenc/icon-design | watch | One commit, one release |
| 8 | Halaska UI | watch | Few prop-driven patterns so far |
| 9 | Interface Design | watch | Product UI, own memory file |
| 10 | Oil UI | watch | Governance behind a paid tier |
| 11 | TulipFarm Sprout | watch | Preview, props not promised stable |

## Refining existing UI is a mechanical job

[Impeccable](https://github.com/pbakaus/impeccable) turns design feedback into named commands: bolder, quieter, distill, typeset, polish, harden. Its deterministic detector carries 63 rules, 31 slop and 32 quality in the pinned engine's `--list-rules` output, with no LLM or API key. Tested pinned at npm 4.13.16 and engine 0.1.51, offline: a clean page scored 0 findings at exit 0, a deliberately sloppy page 10 findings at exit 2, and this blog's built pages 38 findings, mostly low contrast and side-tab cards. Each of the 38 read as a real defect; planted clean and sloppy pages show rules fire, not a false-alarm rate. The 38 came from six root causes, and fixing them with darker chips and accents and no side-tab border took the pages to 0 findings. Dark mode was not checked by the detector, so those contrasts were verified by hand; expect waiver work on a larger site.

Of 24 listed commands, one is the deprecated `craft` alias, leaving 23 active. The detector runs as an agent hook on supported agents, in CI, or as a Chrome extension; rendered-page rules need a URL scan. Install it for named defects, not to certify that a page looks better: counts on clean, sloppy, and blog pages with dark mode unchecked show rules fired, not improvement. Existing UI is the fit; a blank page is where it is weakest. Published rendered-page accuracy would widen the job.

Costs sit in the hooks. In Claude Code they run outside model approval, the first edit can download an engine binary, and catalog telemetry is ask-first: nothing is fetched or sent until answered, opting out costs nothing, and a daily update check still runs separately. Read the skill description before enabling the hook. Impeccable grew out of Anthropic's frontend-design skill, so stacking both as creators duplicates the job.

**Verdict: try, 1. Impeccable** · Effort: 15 min · Evidence: repo, detector tested in sandbox

## A closing surface, then unjudged screenshots

2. [Claude Design moved into Claude](https://support.claude.com/en/articles/17440474-move-from-standalone-claude-design-to-claude) on 14 December, and the standalone site closed the same day. Design now starts in any conversation, Claude Code, or Artifacts. Standalone chats and comments do not move and are unreadable; moved projects open one page at a time without the canvas. Move or download projects and design systems via Artifacts or the library: the project list caps at the 300 most recent, orgs with Artifacts off cannot move or download until an owner enables it, and design systems default off on Enterprise. The move is irreversible, leftovers are deleted sometime after close, and no date is given. Move old projects now; recheck for a deletion date by 24 December 2026.
**Verdict: watch, 2. Claude Design built into Claude** · Effort: 15 min · Evidence: primary help guide

3. [Taste Skill](https://github.com/Leonxlnx/taste-skill) is one skill, `design-taste-frontend`, for company websites, read at metadata level only. It deals palette and font by page kind, one section per screen at desktop width, credited photos, then gates headless-browser screenshots at several widths for up to three rounds; a Stop hook can block finishing until pass or rounds end. Needs Node 22+ and Chrome, Edge, or Chromium, with ffmpeg optional; dashboards are a different job. Quality is a [vendor claim, unverified] and outcome is unmeasured. Promote after a company-page run passes screenshots at widths named before the run.
**Verdict: watch, 3. Taste Skill, company sites only** · Effort: 1 hour · Evidence: vendor metadata

4. [shadcn AI Elements](https://ui.shadcn.com/docs/ai-elements) is not new in this batch: 21 copy-in patterns with agent steps on Trace, no package, code owned locally. [Trace](https://ui.shadcn.com/docs/components/base/trace) adds no roles, per the docs' caveat, so the wrapper supplies semantics. Promote when covered agent activity is worth the copy-in cost.
**Verdict: watch, 4. shadcn AI Elements + Trace** · Effort: 1 hour · Evidence: primary docs

5. [Anthropic frontend-design](https://github.com/anthropics/skills) is Impeccable's baseline. Promote only as a replacement, never stacked as a second creator.
**Verdict: watch, 5. Anthropic frontend-design** · Effort: 15 min · Evidence: repo

| Pick | Verdict | Effort | Evidence | Promotion trigger |
|---|---|---|---|---|
| 6. [Emil Kowalski skills](https://github.com/emilkowalski/skills) | watch | 15 min | repo | Motion-led but broader: mobile, layout-shift, prototype. `learn-taste` turns session corrections into `DESIGN.md` rules, so sole ownership of that file is required. Motion trouble triggers it. |
| 7. [Jaksenc/icon-design](https://github.com/Jaksenc/icon-design) | watch | 15 min | repo | Matches an icon set and audits SVGs, one commit and one release deep. Sustained history retires the objection. |
| 8. [Halaska UI](https://github.com/Halaska-Studio/ui) | watch | 1 hour | repo | Single-file, 8 of 40 patterns prop-driven. More prop-driven patterns promote it. |
| 9. [Interface Design](https://github.com/dammyjay93/interface-design) | watch | 15 min | repo | Taste's product-UI counterpart with its own memory file. Product UI only, as sole memory owner there. |
| 10. [Oil UI](https://github.com/oil-oil/oil-ui) | watch | 1 hour | repo | One direction by default, three-way comparison on request; DESIGN.md governance behind a $19.99 one-time Pro. Pay only if governance is the bottleneck. |
| 11. [TulipFarm Sprout](https://sprout.tulipfarm.ai/installation/) | watch | 1 hour | vendor docs | Preview on React 19 and Tailwind 4, Tailwind prefixes unsupported, props not promised identical to shadcn's, though coexistence with a shadcn app is documented. Leaving preview promotes it. |

Beyond the detector, quality claims are vendor claims or screenshots; stars prove distribution, not taste. Memory is the quiet risk: four tools want to own it. Delete a second memory file before reconciling two.

## Left out, by name

- [UI UX Pro Max](https://www.uiarchives.com/blog/best-agent-skills-for-ui-design): overlaps the creators already covered.
- [Nutlope/hallmark](https://github.com/Nutlope/hallmark): not new, momentum unverified.
- [Nick Saraev's five-repo design-studio listicle](https://www.instagram.com/reel/Dgo1wY4h8W9/): repost, no new delta.
- [@avani.codes vibe-coding carousel](https://www.instagram.com/p/Dg2UZ8uER4n/): generic advice.
- [obra/superpowers](https://www.threads.com/@vaibhavsisinty/post/DgrT22OosKu): not a design pick.
- [Claude Explore saved post](https://www.instagram.com/p/Dg2k2kmoNWv/): product news only.
- [buildwithomar agentic-onboarding reels](https://www.instagram.com/reel/DfVV9bwEYQ2/): taste signal only.
- [chatcn](https://chatcn.dev/llms.txt), TypeUI, and affectUI: no new delta; paid or unverifiable claims.
- [December design-skill listicle post](https://www.instagram.com/p/Dg8CIvBkmqt/): reposts, added no pick.

**Method and evidence**

Coverage: 17 December, primary pages first; only the detector was executed. Taste Skill moved from try to watch because metadata alone cannot carry a try. A judged screenshot run or published detector accuracy would change the ranking.

Move old Claude Design projects first, then run Impeccable's detector in CI mode on one existing page and read the flags before installing anything else.
