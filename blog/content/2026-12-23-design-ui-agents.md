---
title: A checker that opens the page
date: 2026-12-23
lane: design-ui-agents
dek: "Design Skill ships a checker that measures contrast, overflow and focus on phone and desktop."
description: "One untested try for a measurable UI checker, plus CodeAtlas UI at watch and four skips."
author: Nasif Rahman
slug: checker-that-opens-the-page
tags: [ui-craft, design-ui, agent-skills]
scale: quiet
window: 2026-12-22/2026-12-23
skill_version: 2.23.0
try: 1
watch: 1
skip: 4
---

Design, UI & Product Craft · 23 December 2026

# A checker that opens the page

I checked 9 items across 22-23 December; 1 is worth trying, untested by me.

**In short**
- Try Design Skill's checker on one page you already have. It exits non-zero, so it can sit in CI.
- CodeAtlas UI is the watch: a Svelte design system whose agent tools are generated from the component source.
- The rest was another creator pack, an aggregator list, and two social posts with nothing checkable behind them.

## Measure first, argue about taste second

[Design Skill](https://github.com/sumitttt4/Design-skill) is 33 guides behind one entry point. The skill sends each task to one to four of them, across brief, direction, type, components and checks. Thirteen style directions are there if you have nothing, and your existing fonts and colours win if you do. That part overlaps the creator you already run, and I'm not suggesting a second one.

The checker is the reason it is here. `check-ui.mjs` has no dependencies. It scans source for generated-page habits, then, if Playwright is present, opens the page on phone and desktop in light and dark and measures contrast, overflow, clipped text, target size and keyboard focus. It exits with 1 when something fails. A deliberate exception gets an ignore comment, in the open, where review can see it.

The author also says the quiet part plainly: a clean check means none of the measurable faults, not that the page has taste, and no blind comparison against other skills has been run. Good. That is exactly the boundary a checker should claim. It's free and MIT, with no account or key, but the repo is small: 22 stars and no tagged releases, and I read the README only; no code was executed and the guides are uninspected.

Run it against one real screen before you install anything else from it. If it catches a clipped label or a focus state your agent keeps missing, wire it into CI and keep it. If it only finds gradient text you already ban, delete it and lose fifteen minutes.

**Verdict: try, 1. Design Skill checker** · Effort: 15 min (estimate) · Evidence: repo

## Generated, so it can't drift

[CodeAtlas UI](https://github.com/codeatlasdev/ui) reached 5.1.0 on 22 December. It is a Svelte 5 design system for SvelteKit and Astro: 380+ components, full page templates for lists, forms, settings, dashboards, auth and docs, and an OKLCH palette derived from one brand colour. Fourteen design styles restyle the same components.

The agent layer is the interesting design decision. The MCP server, skills and API manifest are generated from the same source as the components, so the props your agent reads are the props you installed. A static check flags unknown components and props with the nearest real name, and an audit renders routes from 320 to 1280 pixels in light and dark for layout and accessibility findings. Storybook made the same bet yesterday from the other side: give the agent the real catalogue, then verify against it.

Why watch? You've got no Svelte project in evidence, the repo has 7 stars, and the scope is enormous for that audience. Heavy pieces like charts and tables are opt-in, which helps. If a SvelteKit screen ever lands on your desk, this is the first catalogue to test. Until then, steal the pattern: generated manifests and a rendered audit beat hand-written agent docs that drift.

**Verdict: watch, 2. CodeAtlas UI** · Effort: 1 hour (estimate) · Evidence: repo

## Named, and left alone

[sauce](https://github.com/abundantbeing/sauce) (created 16 December, 6 stars, 18 skills and 15 styles overlapping the creator job you already have covered); [10 React UI libraries](https://secmunch.com/builders/10-react-ui-libraries-for-claude-code-and-cursor-that-stop-ai-slop) (aggregator list, mostly already-covered or paid-gated libraries); [jibrilhp Agent Skills post](https://www.threads.com/@jibrilhp/post/DhPzBYGjXUz) (social screenshot, unverified); [NabuSuite reel](https://www.instagram.com/reel/DhQdUEfAoS6/) (social promo, unverified).

Start with the exit code: point the checker at one page your agent built, and see what it measures that your eye skipped.
