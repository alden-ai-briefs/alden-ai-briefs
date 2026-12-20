---
title: A design-skill catalog that shows its duds
date: 2026-12-20
lane: design-ui-agents
dek: "Awesome Tested Design Skills runs each skill with and without itself on one brief, then publishes the failures beside the picks."
description: "One untested try for shortlisting design skills from side-by-side test cards, plus Penpot, Kaivian, Glaze and Inert-UI at watch."
author: Nasif Rahman
slug: design-skill-catalog-shows-duds
tags: [ui-craft, design-ui, agent-skills]
scale: normal
window: 2026-12-19/2026-12-20
skill_version: 2.23.0
try: 1
watch: 4
skip: 5
---

Design, UI & Product Craft · 20 December 2026

# A design-skill catalog that shows its duds

I checked 10 items across 19-20 December; 1 is worth trying, untested by me.

**In short**
- Try Awesome Tested Design Skills as a shortlist source, not as another skill to stack on your agent.
- Its test cards are one same-brief pair per skill, run and judged by the catalog maker, so they rank candidates without proving reliability.
- Penpot, Kaivian, Glaze and Inert-UI all wait: each needs a stack decision or more history first.

## The excluded list is the feature

[Awesome Tested Design Skills](https://github.com/komako-workshop/awesome-tested-design-skills) does the thing hype threads skip. Each listed skill was run on the same brief with the same model, once with the skill and once without, and the outputs sit side by side as screenshots or video. The catalog body, updated 20 December, claims 953 skills tested, 231 worth installing and 33 publicly excluded with reasons. The repo description still says 807+, which tells you the header lags the script-generated body; trust the dated body, and treat both as the maker's counts.

The method has a hard ceiling, though. One pair per skill is discovery evidence. The README doesn't name the model, the briefs, a rerun count or who judged each card, and the maker sells the testing. A card can tell you a skill changes output in a direction you like. It can't tell you it does so reliably, or that the page works better for a user. I would use it to cut a shortlist from twenty names to three, then run those three on my own brief.

The bundled `find-design-skills` advisor is the part worth installing. It answers in plain words or reads your repo, returns a ranked shortlist with one tested caveat per pick and a comparison link, and it never installs a skill or edits code. It downloads a small card pack, caches it for 24 hours, and needs bash, curl, tar and python3. I checked its registration metadata and documented method in the README, not the skill text itself, so read that single `SKILL.md` before you let it trigger; it's executable instruction, however advisory. MIT, free, six days old, which is exactly why it stays a lookup tool and not a dependency.

The countercase is real: you already have Taste, Impeccable and Ordinary Interfaces covering creation and review. A catalog adds nothing to a settled stack. It earns its place the week you face a surface none of those cover, motion or decks or diagrams, and would otherwise pick from a reel.

**Verdict: try, 1. Awesome Tested Design Skills** · Effort: 15 min (estimate) · Evidence: repo

## Four surfaces waiting on a decision

[Penpot AI Kit](https://github.com/penpot/penpot-ai-kit) lets an assistant edit a real Penpot file through MCP. Preview checkpoints land before changes apply, and a seven-axis self-grade runs before a screen is called done; that checkpoint habit is the right shape. It needs a Penpot account, an MCP key and the file tab kept open, and its self-grade has no reported error rate. Promote it if Penpot enters your stack, starting on a duplicate file.

**Verdict: watch, 2. Penpot AI Kit** · Effort: 1 hour (estimate) · Evidence: repo

[Kaivian ui-ux-agent-skills](https://github.com/Kaivian/ui-ux-agent-skills) packs 12 product-UI skills, including data tables, forms and AI interface patterns, plus a local MCP server and advisory hooks on frontend edits. Breadth is the appeal and the risk: created 9 December, scripts and hooks uninspected by me, and it overlaps the review job you already covered. It moves up after a sandbox read of its scripts, or a month of maintenance.

**Verdict: watch, 3. Kaivian ui-ux-agent-skills** · Effort: 1 hour (estimate) · Evidence: repo

[Glaze UI](https://github.com/sumitttt4/Glazeui) is an alpha React library built around four finishes, solid, glass, frost and aurora, switched by one `data-material` attribute, with a registry, MCP server and agent skill attached. A finish system is a look commitment, not a pattern fix, and there aren't any releases yet. Wait for a first release, or for the day you actually want a glass material system.

**Verdict: watch, 4. Glaze UI** · Effort: 1 hour (estimate) · Evidence: repo

[Inert-UI](https://inertui.dev/) builds dialogs, popovers and selects on native HTML behavior with no client JavaScript by default, themed through CSS variables; its page claims 64 components at version 0.1.3. That direction matches yesterday's modern-css pick at component level. No license was stated on the page I read, so it waits until that and a release history are visible.

**Verdict: watch, 5. Inert-UI** · Effort: 1 hour (estimate) · Evidence: vendor

## Reels are not shortlists

[yassirHam frontend-skills](https://github.com/yassirHam/frontend-skills) (description says 63 skills, README says install all 69, and the 3D/motion pack overlaps picks you have); [InstaLanding components](https://github.com/RayVelez27/instalanding.ai) (six single-file demos, inspiration with no system to adopt); [Nick Cornelius reel](https://www.instagram.com/reel/DhJORc-gndk/) (showcase, no named pattern); [Bencho reel](https://www.facebook.com/reel/3103054643390658/) (social promo, no primary docs); [10 UI libraries reel](https://www.instagram.com/reel/DhHv0TxhNtx/) (countdown listicle, nothing new named).

Do this first: open the excluded list, read three duds you might have installed from a thread, then ask the advisor for one surface your current stack does not cover. If its caveats match what the cards show, it has earned the lookup job.
