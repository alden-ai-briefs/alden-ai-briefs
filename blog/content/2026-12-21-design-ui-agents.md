---
title: A dashboard skill that can say escalate
date: 2026-12-21
lane: design-ui-agents
dek: "No Slop UI reviews dashboards, forms and tables against concrete bans, then returns PASS, REVISE or ESCALATE with evidence."
description: "One untested try for restrained product UI, plus a popularity catalog, a stub design system and an Impeccable update at watch."
author: Nasif Rahman
slug: dashboard-skill-says-escalate
tags: [ui-craft, design-ui, agent-skills]
scale: normal
window: 2026-12-20/2026-12-21
skill_version: 2.23.0
try: 1
watch: 3
skip: 6
---

Design, UI & Product Craft · 21 December 2026

# A dashboard skill that can say escalate

I checked 10 items across 20-21 December; 1 is worth trying, untested by me.

**In short**
- Try No Slop UI on one dashboard screen before installing anything; its review prompt works on its own.
- The useful part is the escalation rule: accessibility, product and design-system conflicts stop the redesign.
- A popularity catalog and a stub design system wait, while Impeccable polish now checks alignment by default.

## Restraint, with numbers attached

[No Slop UI](https://github.com/LeoStehlik/no-slop-ui) is built for the screens agents make worst: dashboards, forms and tables. Its README bans glassmorphism, decorative gradients and glow, huge rounded cards, heroes inside internal dashboards, fake metric grids, eyebrow labels, bounce or scale hovers, and one-hue purple-blue palettes. Buttons get a 6-10px radius. That specificity is the point. "Make it cleaner" invites another opinion; a radius range and a banned list give the agent something to obey and you something to check.

The review comes before the edit. The agent names the user's main task, checks phone, tablet and desktop widths, flags clipped content and missing states, then returns PASS, REVISE or ESCALATE with evidence. Revise triggers on a hard visual ban or two failed checks. Escalate covers conflicts with accessibility, product constraints or your existing design system, which is the correct answer more often than redesigns admit.

Its before-and-after shows three complete release cards becoming eight visible rows at 1280 by 800, from the same eight sample releases. Read that as an illustration, not proof: the examples include human design decisions and edits, and there are no reruns or an independent judge. I checked the README and its registration metadata, not the skill text itself, so read `SKILL.md` and its references before installing; a skill is executable instruction with your agent's permissions. MIT and free, and the no-install prompt makes the first test cheap.

The countercase is overlap. You already have Impeccable and Ordinary Interfaces for review, and stacking a third reviewer invites contradictory taste. I would not install this beside them permanently. I would run its prompt once on a dense screen and keep it only if the escalation verdict catches something the others wave through.

**Verdict: try, 1. No Slop UI** · Effort: 15 min (estimate) · Evidence: repo

## Popularity is not a test card

[LinklyAI's Awesome AI Design Skills](https://github.com/LinklyAI/awesome-ai-design-skills) lists skills in 11 categories with live demos, example prompts and install commands. Useful for slides, diagrams and 3D, where a screenshot settles more than a description. But ranking is popularity beside stars and installs, with no inspectable check method, where yesterday's tested catalog shows with-versus-without cards. Promote it when that method is published.

**Verdict: watch, 2. LinklyAI Awesome AI Design Skills** · Effort: 15 min (estimate) · Evidence: repo

[ViraUI](https://github.com/vira-soft/viraui-ds) claims the full contract: semantic tokens, Base UI components, charts, motion and six agent skills pointing at specs inside the package. The public repo I read holds a one-line README, two commits and an unclear license. The skill names and free-core claims come from a secondary review, not primary docs I could verify. A design system you cannot read is a promise, not a system. It moves up when the license and package specs are readable on primary pages.

**Verdict: watch, 3. ViraUI** · Effort: 1 hour (estimate) · Evidence: repo

[Impeccable v4.13.20](https://www.impeccable.style/changelog/) landed 20 December. Polish now runs alignment measurements by default on web projects, screenshots settle lazy images without rewriting `loading` attributes, and setup asks before writing global agent files. That last change matters: consent before touching global config is the right default for a tool that runs inside your agent. If you already run Impeccable, update and watch whether the alignment checks flag real drift or just padded bands. Its Loop app also left Beta, but that is a paid surface and outside your free-only rule.

**Verdict: watch, 4. Impeccable v4.13.20** · Effort: 15 min (estimate) · Evidence: vendor changelog

## Named, and left alone

[Onlook](https://github.com/onlook-dev/onlook) (secondary coverage of an existing beta tool, AI features need a paid plan or key, no December release shown); [Once UI](https://bosala.ai/tools/8511) (aggregator listing, commercial use gated behind Pro); [ThinkUI Liquid Glass](https://www.threads.com/@dionis_.s/post/DhKmaDeFvSd) (social demo, no primary docs); [Fruit Design](https://www.instagram.com/reel/DhKeLtmyDvU/) (social promo for a component library); [Claude Skills for Better AI Design](https://www.instagram.com/p/DhLNUEfCGnH/) (listicle leading with Taste Skill, already covered); [Turn Claude into a full design team](https://www.instagram.com/reel/DhL3BffThbZ/) (listicle leading with Emil Kowalski's skills, already covered).

Start with the prompt, not the install: pick your densest dashboard screen, run the No Slop UI review, and see whether ESCALATE ever fires.
