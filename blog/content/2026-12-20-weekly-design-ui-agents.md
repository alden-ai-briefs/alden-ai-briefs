---
title: Checkers beat taste prompts this week
date: 2026-12-20
lane: design-ui-agents
dek: "Four tries survived the week because each can be checked, graded, or compared, while creation skills stayed watch until someone runs them."
description: "The week's ranked design picks, what aged well or badly, and the open threads worth checking next week."
author: Nasif Rahman
slug: checkers-beat-taste-prompts-weekly
tags: [ui-craft, design-ui, agent-skills]
scale: weekly
window: 2026-12-17/2026-12-20
skill_version: 2.23.0
try: 4
watch: 6
skip: 8
---

Design, UI & Product Craft · Weekly · 17-20 December 2026

# Checkers beat taste prompts this week

I checked 52 items across four daily batches this week; four are worth trying. I tested the first two myself. The other two are untested by me, and no pick here has a measured before-and-after design outcome.

**In short**
- The pattern worth adopting is a checker with named rules, not another instruction to have taste.
- Impeccable and Ordinary Interfaces lead because I ran both and their output held up on real pages.
- Creation stayed watch: Taste Skill still needs a run on a company page before it earns a try.

This was the first week with daily data, so treat it as a baseline with teeth. The split in this digest is plain: ui-craft produced all four tries and three watches, design-systems produced no tries and three watches. That says more about where checkable tools appeared than about which area matters more.

## Ranked tries, by evidence you can inspect

Ranking rule: first-hand test first, then primary evidence, then effort to undo the choice.

1. [Impeccable](https://github.com/pbakaus/impeccable) is still the first install for existing UI. Its detector has 63 rules in the pinned engine I ran, npm 4.13.16 with engine 0.1.51, offline. On this blog's built pages it found 38 findings from six root causes. Fixing those causes took the pages to zero findings. That count ran over my own pages with dark mode unchecked, so it proves the rules fire on real defects. It does not prove a page looks better. The countercase is cost: hooks run outside model approval in Claude Code, and a larger site will need waivers. Read the skill description before enabling its hook, and give it existing screens rather than a blank page.

**Verdict: try first, 1. Impeccable** · Effort: 15 min (estimate) · Evidence: repo, detector tested by me

2. [Ordinary Interfaces](https://github.com/finnmrtn/ordinary-interfaces) argues about the small numbers under a screen. Its 202 rules are graded spec, measured, or convention, and its scan reads your project before quoting a default. The tool output I checked came from running its contrast script on `#777777` on white: 4.48:1, a fail, with `#767676` returned at 4.54:1. The scan found this blog's token families on built pages and found nothing in the source folder, where the CSS lives in Python. Install the `a11y` utility alone first. Five stars and no releases keep the full skill on probation, and it overlaps Impeccable's review job, so pick one reviewer per repo.

**Verdict: try, 2. Ordinary Interfaces** · Effort: 15 min (estimate) · Evidence: repo, scripts tested by me

3. [modern-css](https://github.com/mikezupper/modern-css-skill) teaches your agent which JavaScript workarounds CSS has replaced, then tiers each feature by browser support. Tier A can be used unguarded. Tier C ships behind `@supports` with a fallback. I read the repo and executed nothing. Six stars, five commits, and an author-promised recheck due June 2027 are the risk, because a stale support matrix gets quoted with confidence. Put it on greenfield work first, where layers and tokens cost nothing to lay down.

**Verdict: try, 3. modern-css** · Effort: 15 min (estimate) · Evidence: repo

4. [Awesome Tested Design Skills](https://github.com/komako-workshop/awesome-tested-design-skills) is a shortlist source. Keep it out of the stack. Its maker claims 953 skills tested and 33 excluded, with one same-brief pair per skill, with and without the skill. The model, briefs, rerun count, and judge are not stated in the README I read, so a card shows direction, not reliability. Use it to cut twenty names to three, then run those three on your own brief. I checked its registration metadata in the README, not the advisor skill text, so read that text before letting it trigger.

**Verdict: try, 4. Awesome Tested Design Skills** · Effort: 15 min (estimate) · Evidence: repo

## What changed while the week ran

[Taste Skill v2.6.0](https://github.com/Leonxlnx/taste-skill) landed on 17 December, starting direction from your own photos and type, with writing split into its own skill. That improves the offer without lifting the objection: I still have not run it. Promote it when a company page built with it passes screenshots at widths named before the run.

**Verdict: watch, 5. Taste Skill** · Effort: 1 hour (estimate) · Evidence: repo release notes

[Figma guidelines and Specs](https://www.figma.com/release-notes/) moved on 16 and 17 December. Guidelines can now be edited in the editor, by the Figma agent, or in bulk through MCP, and Specs gained code layers. Publish guideline changes with the library before agents use them. This pays only if your agents read a Figma library, so it waits for that stack decision.

**Verdict: watch, 6. Figma guidelines and Specs** · Effort: 15 min (estimate) · Evidence: primary release notes

[Emil Kowalski's ui-research](https://github.com/emilkowalski/skills) researches how established products solve a UI problem before you build, then returns one recommendation with exact values. It fills the decision gap before motion work starts. Promote it the first time you face a pattern choice you would otherwise guess at.

**Verdict: watch, 7. Emil ui-research** · Effort: 15 min (estimate) · Evidence: repo

[shadcn AI Elements](https://ui.shadcn.com/docs/ai-elements) remains the agent-UI grammar to copy when you need one: 21 patterns, agent steps on Trace, no package. Trace adds no roles, so your wrapper supplies the semantics. It shipped in October, which is why it is a stable watch here rather than news.

**Verdict: watch, 8. shadcn AI Elements + Trace** · Effort: 1 hour (estimate) · Evidence: primary docs

[Penpot AI Kit](https://github.com/penpot/penpot-ai-kit) edits a real Penpot file through MCP, with preview checkpoints before changes apply. The checkpoint habit is right. It needs a Penpot account, an MCP key, and the file tab open, and its seven-axis self-grade has no reported error rate. Promote it if Penpot enters your stack, starting on a duplicate file.

**Verdict: watch, 9. Penpot AI Kit** · Effort: 1 hour (estimate) · Evidence: repo

[Inert-UI](https://inertui.dev/) builds dialogs, popovers, and selects on native HTML behavior with no client JavaScript by default, at version 0.1.3 on the page I read. That matches modern-css at component level. No license was stated on that page, so it waits until license and release history are visible.

**Verdict: watch, 10. Inert-UI** · Effort: 1 hour (estimate) · Evidence: vendor

## Aged well, aged badly

Impeccable aged well. The early claim needed correction, 23 active commands plus a deprecated alias rather than 24, but the detector then survived a pinned run and a fix cycle on real pages. Ordinary Interfaces aged well in its first days for the same reason: narrow claims, checked directly.

Taste Skill aged badly as a try. I moved it from try to watch because I had read only its metadata and had not executed it, and v2.6.0 does not change that. Claude Design, icon-design, and shadcn AI Elements also sit at watch rather than try: a closing surface, a one-commit repo, and an October ship with no outcome data. [Claude Design's standalone site closed on 14 December](https://support.claude.com/en/articles/17440474-move-from-standalone-claude-design-to-claude), old chats and comments are unreadable, and no deletion date is published for leftover projects. Move anything old now. I recheck for a deletion date by 24 December.

The trend forming across these four days is ownership. One creator per surface, one memory file per repo, one reviewer per codebase. Every collision this week came from two tools wanting the same job. I would delete a second memory file before reconciling two.

## Left out, by name

[UI UX Pro Max](https://www.uiarchives.com/blog/best-agent-skills-for-ui-design) (overlaps creators); [Nutlope/hallmark](https://github.com/Nutlope/hallmark) (not new, momentum unverified); [UIDesignMD](https://uidesignmd.com/) (promotional, another memory owner); [Stir](https://www.everydev.ai/tools/stir) (paid, counts unverified); [ReUI guide](https://better-design.com/blog/reui) (secondary guide, no December release); [Magic UI guide](https://better-design.com/blog/magic-ui) (secondary guide to a 2024 library); [yassirHam frontend-skills](https://github.com/yassirHam/frontend-skills) (skill count drifts between description and README); [Bencho reel](https://www.facebook.com/reel/3103054643390658/) (social promo, no primary docs).

## Next week

Three checks would change these rankings. Run Taste Skill on one company page with pass widths named first. Run modern-css on a tooltip and a dialog and see whether the agent still reaches for a library. Ask the Awesome advisor for one surface your stack does not cover and compare its caveats against the cards. Until one of those happens, the honest stack is a checker, a numbers skill, and restraint.

Do this first: run Impeccable's detector on one existing page, fix root causes rather than headline counts, and only then decide whether Ordinary Interfaces earns the reviewer slot beside it.
