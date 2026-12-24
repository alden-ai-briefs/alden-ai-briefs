# AI Coding Briefs — system

Taxonomy v2 (2026-12-17, see taxonomy.md): four generalized streams
(stable slugs), eight substreams, controlled tags, promotion rules.
No strict four; no trading/Rust lanes.
1. Agents, Models & Harnesses (`claude-code-coding-agents-brief`; substreams agents, models-evals)
2. Extensions: Skills, Plugins & MCP (`skills-plugins-mcp-brief`; substreams skills-plugins, mcp-tools)
3. Design, UI & Product Craft (`design-ui-for-agents-brief`; substreams design-systems, ui-craft)
4. Workflow, Cost & Evidence (`workflow-optimization-brief`; substreams workflow-cost, evidence-papers)

Cadence (Asia/Dubai): daily ~08:31, weekly digest Sun ~10:07, monthly digest 1st ~10:07.
Sources: Instagram/Threads niche-trending, social search, web, GitHub, changelogs, and saved posts. Tracking is read-only from the Alden accounts; no save/like/follow actions from personal accounts.

Per-lane state in `~/workspace/goals/<slug>/hidden_files/`:
- `seen.md` — dedupe ledger (briefed + rejected)
- `memory.md` — lane memory (sources, entities, trends, feedback, open threads)

Templates in `templates/`: daily-brief.md, weekly-digest.md, monthly-digest.md, seen-entry.md, memory.md.
Rules: dynamic item count (quality bar fixed), dedupe by canonical URL/repo/topic, cross-lane check, delta-only updates, try/watch/skip verdicts, links always.

Presentation: blog-level article + short chat note with visual card.
The blog (live at https://alden-ai-briefs.pages.dev, repo
`alden-ai-briefs/alden-ai-briefs`) uses the A1 Cover Wall design
system — dark-only, black/dark-rust/ink-red, full poster hero,
deterministic SVG covers, seal logo; see blog/README.md "Design
system". Neutral voice, byline Alden AI, no personal name in articles
or site chrome.

## Input depth (95+ loop)
Blog quality is capped by ledger depth, not prose (blind scores 58-74/100 on one-line entries). Every try/watch entry therefore captures enriched evidence at collection time, per templates/seen-entry.md: primary source read, claim verification status/corrections, method/sample for studies, limitations, license/maintenance, pricing/plans, and a first-hand test result when available. Since
2026-12-24 each daily needs at least one first-hand tested try, or a
plain statement why none was testable (desk checks do not count);
scoring is by two independent blind judges on frozen bytes. Articles are written with ~/workspace/custom-skills/blog-writer/SKILL.md from the enriched ledger. Loop log: ~/workspace/ai-briefs/blog-writer-research/input-depth-loop.md.

## Scoring (recalibrated 2026-12-17)
One scale: blind /100 per `tools/blind-scorer.md` (Content 30, Evidence 25,
Voice 20, Structure 15, RSS 10; anchored, caps first, deductions enumerated).
The /70 rubric is killed — no conversion or dual-reporting. Lint is the
mechanical publish gate; the blind score is tracked quality (65–74 =
publishable daily brief, ≥75 strong, 55–64 revise/note, <55 hold; 90+ only
per the written 90-spec). Self-scores are a revision checklist only, never
the article's reported score. Scorer sees the article only — no prior scores,
ledger, or skill; contamination must be declared in the score record.

## Which score gates (spec C, 2026-12-17)
Lint gates publication mechanically; the blind band gates
publish-vs-hold: ≥75 strong, 65–74 publishable, 55–64 revise once then
note-with-weakness or hold, <55 hold, 90+ aspiration only. There is no
higher publish bar — disclosed all-untested tries cap ≤79 by rubric
(`tools/blind-scorer.md`, the single home of anchors/caps; skill and
this README carry bands only). Every score is appended to
`tools/scores.csv` (date, slug, rubric_ver, scorer_type, total, 5 dims,
caps, sha256 of article bytes, source log); blind ×1 is reported as a
range (±10) until ≥10 v3 scorer pairs exist. Any post-score edit over
1 line voids the score: re-lint, then re-score.

Article frontmatter is exact-keys, lint-enforced
(`tools/article_lint.py`): title, date, lane, dek, description, author,
slug, tags, scale, window, skill_version, try, watch, skip (+updated on
correction); unknown keys error. scale/window/skill_version required
from 2026-12-18, warn-only on earlier articles. Fixed order: draft →
article_lint → humanizer → article_lint again → blind score → promote
by **move** (`mv` drafts/ → content/, never copy) → build under
`tools/build_lock.py` → `tools/log_run.py`. Exact commands:
blog-writer SKILL.md "Delivery" (crons carry the same text).

## Ledger/input fields (spec D, 2026-12-17)
Canonical schema: `templates/seen-entry.md` (enforced by
`tools/ledger_lint.py` from 2026-12-18, warnings before). Key fields:
- `discovered_via:` closed vocab, split from author/source:
  `changelog-poll|github-trending|social|aggregator|saved|search|vendor|registry|other`
  plus detail (handle/feed/query; discovery URL if ≠ canonical).
- Canonical URL = the entity's own URL/repo. An aggregator/social URL
  is discovery evidence, never canonical.
- `event_date:` release/post date (≠ section/collection date), or
  `unknown`.
- Coverage: one `- coverage:` line per lane-day section with entries,
  per channel checked/skipped + new count (negative evidence; format
  in seen-entry.md).
- Pollable watchlist in lane `memory.md` under `## Poll first`:
  `- <entity> | poll: <changelog/releases URL> | last_polled: <YYYY-MM-DD> | result: <latest seen or "no change">`
  Poll before the discovery sweep; update `last_polled`/`result`.
- Source scorecard in lane `memory.md`: counts per source/channel
  (n, try/watch/skip, corrections); a quality score only at n≥10.
- `[delta]` follow-ups carry the prior canonical URL + `ref: <date
  prior title>`; enrichment merges into entries (no detached
  enrichment sections); try entries pin version/read-date (License
  line: version/date from primary page; GitHub repo roots are mutable,
  so record what was read when); watch requires a `Revisit:` trigger.

## Observability, feedback, registry, claim checks (2026-12-17)
- Health: `python3 tools/system_check.py` (read-only; FAIL = records
  contradict or a gate file is gone, WARN = expected pre-cutover state:
  empty runs.jsonl, stale drafts, placeholder RSS base). Run it before
  diagnosing a lane and after any tools/templates change.
- runs.jsonl is never seeded by hand: first record comes from a real
  cron run via tools/log_run.py; `log_run.py --check` validates syntax,
  system_check adds emptiness/duplicate detection.
- Feedback loop spec: templates/feedback-loop.md (footer ask, predict
  before feedback, silence = no signal, saves != endorsement). Cron
  bodies do not carry the footer yet — queued, see
  swarm/overnight-system.md; parent adds it when relaying until then.
- Source registry schema: templates/source-registry.md (per-lane rows in
  memory.md "## Source registry"; poll:yes rows mirror into Poll first).
- Claim verification: templates/claim-verification-checklist.md
  (scope-check before believing a number; lint pass != verified).
- Gate order (single statement): dedupe -> ledger append -> ledger_lint
  (all four) -> draft in drafts/ -> article_lint -> humanizer ->
  article_lint again -> blind score + scores.csv row -> mv to content/
  -> build under build_lock -> verify dist/feeds -> log_run exactly once
  -> chat note with feedback footer.

## Permissions & decisions
- Publishing: live. Card-free publish via `tools/publish_gh.sh` syncs
  only the publish set (`README.md`, `wrangler.toml`, `blog/build.py`,
  `blog/README.md`, `tools/frontmatter.py`, `blog/content/`) to
  `alden-ai-briefs/alden-ai-briefs`; Cloudflare Pages deploys
  https://alden-ai-briefs.pages.dev with RSS. Everything else in this
  workspace is local-only.
- First-hand tests: $0 only, free tests. Sandbox installs approved
  (isolated, inspected first, no credentials/spend).
- Auto-publish: articles passing lint/gates publish automatically;
  held only on gate failure or score <55.
- Feedback: one-tap feedback per brief feeds calibration; silence is
  no signal.
- Voice: neutral voice, byline Alden AI, never a personal name in
  articles; blog-writer skill lint enforces it.
- Lanes: taxonomy v2 (taxonomy.md). Generalized streams/substreams/tags;
  promote only on criteria there. No trading/Rust lanes.

## Local-only artifacts & archive (2026-12-24 cleanup)
Not in the publish set: `swarm/` research notes, `swarm-5x7x15/`,
`blog-writer-research/`, `blog/drafts/`, `blog/claims/`,
`blog/prototypes/` sources + `merge-specs/`,
`blog/redesign-2026-12-24/` retained evidence (before-*, final
pass8-*, pass3-covers-contact-sheet.png, pass4-audits/,
skills-guidance.md), `sandbox/` test logs/fixtures, and `archive/`.
Stale reinstallable installs, prototype/intermediate screenshots and
the sandbox design-skill clone were deleted 2026-12-24; swarm scratch
dirs and early blog-ui notes were archived to
`archive/swarm-scratch-2026-12-24.tar.gz` and
`archive/blog-ui-notes-2026-12-24.tar.gz` before deletion. Do not
reference deleted paths as live files; restore from `archive/` if a
scratch note is ever needed.
