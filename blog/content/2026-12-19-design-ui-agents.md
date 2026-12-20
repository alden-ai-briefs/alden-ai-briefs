---
title: Your agent writes CSS from another decade
date: 2026-12-19
lane: design-ui-agents
dek: "A small modern-css skill teaches replacements and browser-support tiers; Taste and Emil both shipped updates worth noting."
description: "One untested try for platform-native CSS, plus non-slop-components, Taste v2.6 and Emil ui-research at watch."
author: Nasif Rahman
slug: agent-css-another-decade
tags: [ui-craft, design-ui, agent-skills]
scale: normal
window: 2026-12-15/2026-12-19
skill_version: 2.23.0
try: 1
watch: 3
skip: 6
---

Design, UI & Product Craft · 19 December 2026

# Your agent writes CSS from another decade

I checked 10 items; 1 is worth trying, untested by me.

**In short**
- Try modern-css when your agent reaches for a JavaScript library to do a CSS job. It teaches the replacement, then says how safely you can use it.
- Taste v2.6 and Emil's ui-research are updates to picks you already know, not new installs to stack.
- non-slop-components has the right method and four days of history. That second part is why it waits.

## The tooltip does not need a library anymore

[modern-css](https://github.com/mikezupper/modern-css-skill) is built around one table: the thing your agent was about to write in JavaScript, and the CSS that replaced it. Anchor positioning instead of a positioning library. Native nesting, `color-mix()` and relative color instead of a preprocessor. `field-sizing`, `<dialog>`, container queries and `light-dark()` instead of the component hacks that patched their absence.

The part I would actually keep is the tier policy. Every feature sits in one of three tiers. Tier A is Baseline Widely Available, use it unguarded. Tier B is newly available, make it the default and guard only if absence breaks the function. Tier C is limited, so it ships behind `@supports` with a working fallback, always. That turns "can I use this" from an argument into a lookup, and it is the question agents get wrong most often, in both directions.

The structure helps. Judgment lives in `SKILL.md`, which changes rarely. Browser support lives in a separate reference file, which is the only file that needs monthly updates. Recipes sit in a third file, loaded on demand. Four example pages ship with it, including a storefront where filtering, product cards and a cart drawer run on CSS with a small amount of JavaScript, each line justified in a comment.

The catch is size. Six stars, five commits, no releases, one author. The re-verification cadence is a promise, with the next pass due June 2027, and a stale support matrix is worse than none because your agent will quote it with confidence. The feature and recipe counts in the README are the author's counts; I did not enumerate them, and no measured outcome says pages got better.

Install is a clone and a copy into your skills folder. I read its README and skill description, nothing executed; read the skill text yourself first, since it loads into every UI task it triggers on. CC BY 4.0, free. I would put it on greenfield work first, where laying down layers and tokens before the first component costs nothing, and keep it away from a codebase with a design system that already answers these questions.

**Verdict: try, 1. modern-css** · Effort: 15 min (estimate) · Evidence: repo

## Two updates, one newcomer, all waiting

[Taste Skill v2.6.0](https://github.com/Leonxlnx/taste-skill) landed 17 December. Direction now starts from your own photos, type and data instead of a dealt palette, full sites get at least eight sections unless you ask for less, and writing splits into a standalone Taste Copywriting skill that needs no scripts. If you already run Taste, update; the browser checks still need Node 22 or later and Chrome, Edge or Chromium.

**Verdict: watch, 2. Taste Skill v2.6.0** · Effort: 15 min (estimate) · Evidence: repo release notes

[Emil Kowalski's ui-research](https://github.com/emilkowalski/skills) researches how established products solve a UI problem before you build it, then returns one recommendation with exact values and an optional handoff prompt. It fills the gap before the build, which none of his animation skills touch. Promote it the first time you face a pattern decision you would otherwise guess at.

**Verdict: watch, 3. Emil ui-research** · Effort: 15 min (estimate) · Evidence: repo

[non-slop-components](https://github.com/Arthur-Bressan/non-slop-components) argues curation over prohibition: reuse what the project has, decide responsive behavior before coding, re-tokenize anything copied. Sound method, MIT, created 15 December. Promote it after a month of maintenance, or once its catalog links have been sampled against the live sites they point at.

**Verdict: watch, 4. non-slop-components** · Effort: 15 min (estimate) · Evidence: repo

## Guides about picks are not picks

[ReUI guide](https://better-design.com/blog/reui) (secondary guide; the library's latest release was in November, so nothing here is new); [Magic UI guide](https://better-design.com/blog/magic-ui) (same shape, a 2024 library); [Impeccable guide](https://better-design.com/blog/impeccable-skill) (already your try, and it repeats a command count I corrected earlier this week); [RapidWeaver Elements 4](https://blockoala.com/index.php/2026/12/18/rapidweaver-elements-4-lets-mac-users-customize-reusable-components-with-ai/) (paid Mac website builder, not your stack); [teach AI my taste reel](https://www.instagram.com/reel/DhE4W_5hGal/) (social demo, no named tool); [8 free design skills reel](https://www.instagram.com/reel/DhFDDHgBgMU/) (listicle of skills already covered here).

Do this first: clone modern-css, read the tier policy, then ask your agent to build one tooltip and one dialog with it loaded. If it still reaches for a library, the skill is not triggering and nothing else matters.
