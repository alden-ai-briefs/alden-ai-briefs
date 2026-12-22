---
title: Design files that live in the repo
date: 2026-12-22
lane: design-ui-agents
dek: "Elyx puts plain-text design files beside your code with a free editor and CLI, and Storybook 11 gives agents a headless way to check components."
description: "One untested try for repo-native design files, plus Arc UI v2, Uizze skills and a Storybook 11 delta at watch."
author: Nasif Rahman
slug: design-files-live-in-repo
tags: [design-systems, design-ui, agent-skills]
scale: normal
window: 2026-12-21/2026-12-22
skill_version: 2.23.0
try: 1
watch: 3
skip: 5
---

Design, UI & Product Craft · 22 December 2026

# Design files that live in the repo

I checked 9 items across 21-22 December; 1 is worth trying, untested by me.

**In short**
- Try Elyx on one screen: the design is a plain-text file in your repo, and the editor and CLI are free.
- Storybook 11 is the other half of the same move, with agent skills and a headless CLI for checking components.
- Arc UI v2 and Uizze wait: one is a fresh redesign with no releases, the other's best material sits behind a paid plan.

## A canvas your agent can diff

[Elyx](https://elyx.design) came out of beta on 17 December, and I missed it in that day's sweep, so this is a catch-up, not breaking news. The bet is simple. A design is a human-readable `.elyx` text file that lives beside your code, so a design change shows up as a Git diff and any agent can read or edit it through the free CLI, with no hosted connector in between. The editor is free for macOS, Windows and Linux, the Claude Code and Codex plugins are free, and React components can sit on the canvas as real code instead of a redrawn copy. Tokens can be shared with React in either direction.

Handoff drift is the tax on every design-to-code workflow I have covered here: the file says one spacing value, the code says another, and nobody notices until review. Elyx claims broken references and drift get caught before review. Vendor claim, untested by me, and the editor is proprietary even if the format is documented plain text. Five days out of beta is five days.

The paid line is at least clear. Free covers the editor, CLI, plugins and React canvas, using your existing agent subscriptions, and provider costs and limits still apply. Pro is €20 per seat per month for multiple agents on one canvas, share links, commenting and Git worktrees. Real-time collaboration, scheduling and extensions are listed as coming soon to Pro, so do not buy it for those. Test it the cheap way: one real screen, one agent edit through the CLI, then read the diff. If the diff is readable, the thesis holds. If it is soup, delete the folder and you have lost an afternoon.

**Verdict: try, 1. Elyx** · Effort: 1 hour (estimate) · Evidence: vendor

## The workshop goes headless

[Storybook 11](https://storybook.js.org/blog/storybook-11) shipped on 1 December, and I only caught a later patch at the time, so here is the release itself. Four official skills walk an agent through the loop: `component-docs` to learn your components before building, `write-stories` to capture states, `test-stories` to run them as component tests with accessibility checks, and `ui-review` to show you only what changed. Underneath is a headless `storybook tools` CLI that attaches to the dev server only when it needs a browser, which is what makes parallel worktree agents practical. CSF 4 stories are type-safe factories, and docgen covers React, Vue, Angular, Web Components and Svelte.

The numbers need their caveat in the same breath: Storybook's own December benchmark, 650 runs with Opus 5 on one design-system app, reports up to 41% faster tasks, up to 31% fewer tokens and up to 16% leaner code with the skills. Vendor lab, "up to" doing heavy lifting, nobody independent has rerun it. If you already have a Storybook repo, upgrade and watch whether `component-docs` stops the agent inventing components you already own. If you do not, adding Storybook for the skills alone is a bigger decision than this brief can make.

**Verdict: watch, 2. Storybook 11** · Effort: 1 hour (estimate) · Evidence: measured (vendor lab)

## Motion tokens, no Tailwind required

[Arc UI](https://github.com/kuratlielia/uiarc) updated to v2 on 21 December: 122 free components and 15 free blocks, MIT, installed as source through the shadcn registry. Two choices separate it from the pile. Styling is plain CSS modules, so it works in Next.js and Vite with or without Tailwind, and motion comes from shared spring presets with a reduced-motion path for every animation. Semantic tokens drive color, radius, type and motion in light and dark, and dark values are tuned separately rather than inverted. It also ships an MCP server, an agent skill, llms.txt and Markdown docs, which is expected now, but still good to see.

Why watch and not try? The v2 redesign is days old, there are no tagged releases to pin to, and some showcase items are Pro and not in the repo. There is also a sharp edge in the README: your `components.json` needs a Radix style, because with a base style the CLI rewrites Radix props and some items stop compiling. That honesty earns it a revisit at first release, or sooner if a project without Tailwind needs motion components that respect reduced motion.

**Verdict: watch, 3. Arc UI v2** · Effort: 15 min (estimate) · Evidence: repo

[Uizze](https://github.com/uizze/uizze) is five free design skills, including `anti-ui-slop` and an `image-to-ui` skill that implements a screenshot then renders and compares. The skills work without an account. The catch is where the value sits: real app screens, flows, design systems, licensed fonts and icons come through its MCP server, and that requires a paid plan. Browsing references on the website is free. You already have a creator and two reviewers in your setup, so a third opinion is not the gap; real reference material might be, but not at a paid gate under your free-only rule. I did not read the skill files themselves, so treat the workflow descriptions as the README's word.

**Verdict: watch, 4. Uizze** · Effort: 15 min (estimate) · Evidence: repo

## Named, and left alone

[easeUI](https://github.com/rjcuff/easeui) (23 stars, license metadata says NOASSERTION against an MIT claim in its README, overlaps Arc); [Top 10 Agent Skills for Design](https://tutorialsdojo.ai/blogs/design-agent-skills) (install-ranked aggregator list of mostly already-covered skills); [Figma Agent reel](https://www.instagram.com/reel/DhN9Ktwh8e0/) (social demo, nothing beyond the Figma agent already polled); [UX Pilot frontend design skill](https://github.com/uxpilot-ai/frontend-design-skill) (hosted canvas and sign-in, overlaps Elyx); [shamimwhois design-skills post](https://www.facebook.com/shamimloop/posts/pfbid0V9ASTJcmXxjPWcnj8SEVKn1BVnZ8wP2BUpoSahqfELpoHrXTuJPgsHRLhQegpcR3l) (social screenshot, unverified).

Start with the diff: put one screen in Elyx, ask your agent to change it through the CLI, and read what lands in Git.
