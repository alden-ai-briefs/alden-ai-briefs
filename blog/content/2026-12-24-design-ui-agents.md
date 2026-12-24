---
title: The checker caught the gradient, missed the text
date: 2026-12-24
lane: design-ui-agents
dek: "I ran Design Skill's checker on a planted page and this blog's index, and it missed two faults I planted on purpose."
description: "A first-hand test of the Design Skill checker, plus four watches on screenshot tolerances, character-first skills, shape modes and a no-license recordings library."
author: Nasif Rahman
slug: checker-caught-gradient-missed-text
tags: [ui-craft, design-ui, agent-skills]
scale: normal
window: 2026-12-24
skill_version: 2.24.0
try: 1
watch: 4
skip: 14
---

Design, UI & Product Craft · 24 December 2026

# The checker caught the gradient, missed the text

I checked 19 items today. One is worth trying, and this time I ran it myself before saying so.

**In short**
- Try the [Design Skill](https://github.com/sumitttt4/Design-skill) checker in CI. I ran it sandboxed today: planted faults failed, a clean page passed.
- Its misses are named below. A checker with known blind spots beats a taste score with none.
- Four watches follow, led by screenshot tolerances that quietly pass real regressions.

## Yesterday's untested try, run today

[Design Skill](https://github.com/sumitttt4/Design-skill) was yesterday's try on README evidence alone. That was the weak part, so I inspected `check-ui.mjs` first: 455 lines, Node built-ins only, no dependencies, and the static scan only reads files. Then I ran it in a no-network sandbox on three files; the executed code and its tool output are what I checked, not its skill description.

A planted page with a purple-to-blue gradient and buzzword copy failed with exit code 1, as it should. A clean page passed with no findings. This blog's own index page passed too, with one warning: em dashes in interface copy, grouped across four lines instead of repeated per line. Good call. Warnings you have to scroll past get ignored.

Now the misses, because they decide how far to trust it. Gradient text written with the `-webkit-background-clip` prefix was not flagged; the rule deliberately excludes that prefix and my fixture had no unprefixed declaration beside it. And only the first buzzword on a line gets reported, so three more vague claims on the same line passed silently. Neither miss is fatal. Both point the same way: this is a floor, as its own output says, not a design review.

The countercase is overlap. You already run a reviewer, and a second static checker earns its place only if it catches a class your current setup misses in CI, where nobody has to remember to run it. The rendered-page checks, contrast and overflow and focus at phone and desktop widths, need Playwright in the project and I did not test those. Wire the static scan into one repo, plant one fault, and keep it only if the exit code changes a merge.

**Verdict: try first, 1. Design Skill checker** · Effort: 15 min · Evidence: measured

## Tolerances that pass the regression

2. [Visual Regression Testing](https://afeezadebayo.com/skills-md/frontend-development/frontend-testing/visual-regression-testing/) measured what Playwright defaults hide. At threshold 0.2 a button shifting one amber shade passed; a missing 24-pixel icon passed under a 1% pixel ratio. Author-run on Linux at 1280 by 720, checker error unreported, and I have not executed its audit script. Promote it when I run that script on a planted fixture.
**Verdict: watch, 2. Visual Regression Testing** · Effort: 1 hour (estimate) · Evidence: vendor

3. [Silicon Design](https://github.com/drevendev/Silicon-Design) shipped release 2026.12.22.1, five skills aimed at character over polish. Its own comparison, six fresh-context runs on three briefs, did not establish a win, and the README says so plainly. That honesty is why it is here; another creator system is why it is only a watch. Promote it on real-product before-and-after evidence.
**Verdict: watch, 3. Silicon Design** · Effort: 1 hour (estimate) · Evidence: repo

4. [Create UI 2.0](https://createui.co/docs/changelog/2026-12-create-ui-2-0-0) is in beta and makes corner shape a mode: one `data-shape` attribute restyles every corner inside it. The migrations preview with `--dry-run` before writing, which is how breaking design-system changes should ship. Paid tiers and beta status keep it at watch; promote it at stable 2.0.
**Verdict: watch, 4. Create UI 2.0** · Effort: half-day (estimate) · Evidence: vendor

5. [Open UI](https://github.com/21ar/open-ui) collects thousands of recorded app interactions with design guides an agent can query. It also has no license, and the recordings show other companies' apps, so reuse rights are unclear at best. Look if you must; do not build on it. Promote it only if provenance and a license appear.
**Verdict: watch, 5. Open UI** · Effort: 15 min (estimate) · Evidence: repo

## What the rest was

[Tempo Visual Review](https://innoviumtechnologies.com/blog/tempo-turns-storyboards-into-visual-regression-testing) (aggregator guide only); [AgentVision](https://www.skillget.dev/listings/amitpatole-agent-vision?lang=en) (heavy dependencies, stale); [frontend-ui-engineering](https://skillhub.build/addyosmani/agent-skills/frontend-ui-engineering/) (listing, rules you have); [Design Agent Skills 0.2.0](https://github.com/vdigitaldesign/design-agent-skills) (no UI pattern); [refactoring-ui-skill](https://agentsllm.dev/skill/jaywilburn-refactoring-ui-skill) (nothing new); [UI UX Pro Max](https://github.com/nextlevelbuilder/ui-ux-pro-max-skill) (creator pack, unverified); [liquid-glass](https://github.com/bilalgursen/liquid-glass) (WebGL commitment); [Tone UI](https://github.com/realchendahuang/tonenote) (curl-pipe install); [kubai-icons](https://github.com/kubai087/kubai-icons) (icon commitment); [surbhi.uiux reel](https://www.instagram.com/reel/DhTHTSKzK6x/) (social, unverified); [deluxewebsite carousel](https://www.instagram.com/p/DhQLCSdnTMJ/) (social, unverified); [theedgarr carousel](https://www.instagram.com/p/DhRjWEHJVUZ/) (social, unverified); [web-ui-tools issue](https://github.com/craft-agent/web-ui-tools/issues/97) (bug report); [Morrison-Lab check-accessibility](https://github.com/Morrison-Lab/gha) (internal action).

Start with the planted fault. Point the checker at a page your agent built, break one thing on purpose, and see whether the exit code earns a place in CI.
