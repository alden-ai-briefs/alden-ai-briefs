---
title: Evidence grades beat another taste rule
date: 2026-12-18
lane: design-ui-agents
dek: "Ordinary Interfaces grades every UI number by evidence and scans your system first; I ran its scripts and they held up."
description: "One tested try for agent-built UI, plus Hashbrown, Figma guidelines and Specs, and Cinetic held at watch with triggers."
author: Nasif Rahman
slug: evidence-grades-beat-taste-rules
tags: [design-ui, agent-skills, design-systems]
scale: normal
window: 2026-12-15/2026-12-18
skill_version: 2.23.0
try: 1
watch: 3
skip: 7
---

Design, UI & Product Craft · 18 December 2026

# Evidence grades beat another taste rule

I checked 12 items; 1 is worth trying. I executed its scripts and checked the tool output myself; the rest are untested by me.

**In short**
- Try Ordinary Interfaces for the small numbers under a screen. Its rules say how well each number is evidenced, and step 0 reads your codebase before quoting a default.
- Hashbrown and Figma stay watch: both are real, both only pay off on a stack or library you already run.
- Cinetic is the odd one out. It makes demo films, not product UI, so it waits until you need a film.

## The muted label fails by one hex digit

That is [Ordinary Interfaces](https://github.com/finnmrtn/ordinary-interfaces) in one example. An agent guesses `#777` for muted text, plausible and wrong: 4.48:1 on white, under the 4.5:1 AA floor. I ran its contrast script on that pair. It failed the pair, exited 1, and `--fix` returned `#767676` at 4.54:1. Small. Exactly the kind of small that ships.

The skill carries 202 UI rules across 16 reference files. I added the per-file counts and they sum to 202. Every rule is graded: `[spec]` is normative, `[measured]` cites a study, `[convention]` is industry practice with no primary source and never gets quoted as more. That grading is the point. Most design skills hand your agent numbers with the same confidence whether they came from WCAG or from someone's blog.

Step 0 matters as much. `scan` reads what your project already decided before quoting a default. On this blog's built pages it found the 9 token families, the scales, and the focus-visible, reduced-motion and tabular-nums flags. On the source folder it found nothing: the CSS lives in a Python build script. Know that limit before trusting a clean scan.

Seven commands split the work: `scan`, `a11y`, `review`, `build`, `contrast`, `space`, `rule`. The three workflows only run when you type them. The four utilities can run on their own, because they return a measurement, not an opinion. I checked `space` too: 16px padding around a 24px gap came back 0.67x and failed, with the exemption named for dense tables and bordered containers.

Install the utilities first, not the whole skill:

`npx skills add finnmrtn/ordinary-interfaces --skill a11y`

That keeps context cost down. It overlaps Impeccable's review job, so pick one reviewer per repo: Impeccable catches slop patterns, this argues about numbers.

The caveats are real. Five stars, 8 commits, no releases, latest changelog entry 2.2.0 dated 4 November. MIT, free. No measured outcome says pages got better. What I verified is narrower: the counts add up, the scripts measure what they claim on the pairs I planted, and the scan reads a real built site correctly.

**Verdict: try, 1. Ordinary Interfaces** · Effort: 15 min (estimate) · Evidence: repo, scripts tested by me

## Agent UI grammar, if you are already on Hashbrown

[Hashbrown 0.9.0](https://hashbrown.dev/blog/2026-12-15-hashbrown-v-0-9-0), shipped 15 December, groups consecutive successful tool calls of the same identity, and a failure breaks the group. Subagent runs get their own rows keyed per run, citations collapse per turn, retries are opt-in and pre-stream only. It is a breaking pre-1.0 release, and the examples are vendor demos, not outcome evidence. If your agent UI already runs on Hashbrown with React or Angular, this grouping is the shape Trace taught yesterday, in your stack. If it does not, shadcn's copy-in patterns remain the cheaper grammar. Promote on a 1.0, or the day you build generative UI on Hashbrown.

**Verdict: watch, 2. Hashbrown 0.9.0** · Effort: 1 hour (estimate) · Evidence: vendor changelog

## Figma guidelines now have an editor, and Specs got code layers

Figma's [release notes](https://www.figma.com/release-notes/) show two steps in two days. On 16 December, design-system guidelines became editable in the editor, by the Figma agent, or in bulk through MCP, with one rule worth memorising: publish guideline changes with your library before agents use them. On 17 December, Specs gained code layers you can drag in and open to edit, plus mentions, video, highlights and PDF export.

Both only pay if your agents read a Figma library. Guideline quality is still manual, no measured outcome backs either change. Promote when you maintain such a library, or guidelines gain versioning and audit.

**Verdict: watch, 3. Figma guidelines and Specs** · Effort: 15 min (estimate) · Evidence: primary release notes

## A demo film is not a screen

[Cinetic v3](https://github.com/Leonxlnx/cinetic) makes launch films from a brief. You get the film plus editable code. It is MIT, from the Taste Skill author. The render stack is heavy: Python 3.10+, FFmpeg, numpy, scipy, skia-python, uharfbuzz, opencv. Sound recordings carry their own terms. I did not run it. It earns its place the week you need a product film.

**Verdict: watch, 4. Cinetic v3** · Effort: half-day (estimate) · Evidence: repo

## Left out, by name; skim only

Figma managed authorization in ChatGPT (enterprise SAML admin setup, beta, no UI craft); [Unison by craft.work](https://www.instagram.com/reel/DhDHs9oAuaC/) (social promo, rebuild-cost claim unverified); [/unslop reel](https://www.instagram.com/reel/DhDrPjjtg8g/) (social claim, no canonical repo, overlaps the anti-slop job above); [UIDesignMD](https://uidesignmd.com/) (promotional post, counts unverified, another memory owner); [Stir](https://www.everydev.ai/tools/stir) (paid, vendor counts unverified, overlaps Taste); [Memorisely prototypes carousel](https://www.instagram.com/p/DhDCyypmk_o/) (tutorial promo, no pattern to hand an agent); [7 things designers need in the AI era](https://www.instagram.com/p/DhCzQ72jPrF/) (listicle).

Do this first: install the `a11y` utility alone, run it on one screen you own, and check whether its failures are failures you agree with. That answer decides whether the full skill earns its context.
