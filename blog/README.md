# The Agent Brief — static blog + RSS

Blog-level home for four AI-coding brief lanes. GitHub repo `alden-ai-briefs/alden-ai-briefs` +
Cloudflare Pages deploy, live at alden-ai-briefs.pages.dev.

## Layout
- `drafts/*.md` — staging. Articles are written here first and moved to
  `content/` only after every gate passes (see Pipeline below).
  `build.py` never reads `drafts/`, so a held or
  in-progress article cannot be shipped by another lane's build.
- `content/*.md` — published articles, Markdown + frontmatter
  (`title, date, lane, dek, description, author, slug, tags, scale,
  window, skill_version, try, watch, skip`, plus `updated` only on
  correction; parsed by the shared `../tools/frontmatter.py`, matched
  quotes stripped, frontmatter `slug` is the article URL).
  `scale/window/skill_version` are required fields, not extras: always
  include them in a new draft — lint ERRORs if any is missing on an
  article dated >= 2026-12-18 and WARNs on earlier dates (the cutover
  is never a retroactive rewrite of the 2026-12-17 articles). Per
  blog-writer skill (v2.27.0 at last update): `scale` is exactly one of
  `normal|quiet|watch-only|big|weekly|monthly`, chosen by cadence then
  counts (weekly/monthly digests always `weekly`/`monthly`; daily
  watch-only = 0 try and 1+ watch, quiet = 1-2 try/watch with at least
  one try, normal = 3-6 try/watch, big = 7+ try/watch); `window` is
  the inclusive window of data actually checked, `YYYY-MM-DD` or
  `YYYY-MM-DD/YYYY-MM-DD` (real dates, start <= end <= `date`) — the
  coverage checked, not the calendar period or publication date unless
  that is what was checked; `skill_version` is the bare semver in the
  skill's `metadata.version` at drafting (2.27.0 at last update, no `v` prefix,
  never copied stale from a template), unchanged by a later correction
  unless redrafted under a newer skill. Lint enforces presence (from
  the cutover), the scale enum, window shape/real dates/order and
  skill_version semver shape; scale-vs-counts, window-vs-coverage and
  skill_version-vs-metadata are editorial, checked by hand. Lane keys:
  `claude-code-agents`, `skills-plugins-mcp`, `design-ui-agents`,
  `workflow-optimization`. Writing here *is* publishing.
- `build.py` — Python stdlib-only generator (no installs).
- `dist/` — built site (local build output, gitignored, rebuilt on
  deploy): `index.html`, `tries.html`, `topics.html` + `topics/`,
  `digests.html`, `archive.html`, `search.html` + `search-index.json`,
  `lanes/<lane>.html`, `articles/<slug>.html`, `covers/<slug>.svg`,
  hashed `assets/` (CSS/JS/fonts), `rss.xml` (full-text RSS 2.0,
  capped 100 items) + styled-RSS assets, `feeds/<lane>.xml` (per-lane,
  capped 50), `404.html`, `_headers`, `manifest.webmanifest`,
  `sitemap.xml` + `robots.txt` (BASE-relative; 404/feeds
  excluded from the sitemap), `og.png` (generated 1200×630, referenced
  as `og:image` on canonical pages). Article h2s carry permalink
  anchors. Build is atomic: validate → tmp → verify (counts, XML, GUID
  host/prefix = base, no orphan HTML, no raw `|---|`, no `Reply like:`
  chat footer) → swap; a failed verify leaves the previous `dist/` intact.
  Duplicate bodies/slugs and future dates are rejected (excluded + exit 1).

## Build
```sh
cd ~/workspace/ai-briefs/blog
BLOG_BASE_URL=https://alden-ai-briefs.pages.dev \
  python3 ~/workspace/ai-briefs/tools/build_lock.py --lane manual -- \
  python3 build.py
```
(Always via the build lock — see "Build lock / stagger" below.)
Default base is the live `https://alden-ai-briefs.pages.dev`.
Changing base (e.g. a custom domain) changes every GUID — rebuild
with the new `BLOG_BASE_URL` and treat it as a feed migration.

## GUID / base URL
Base URL is `https://alden-ai-briefs.pages.dev` (Cloudflare
Pages project `alden-ai-briefs`, live). Article URLs are
`<base>/articles/<slug>.html`; RSS GUIDs are those URLs
(`isPermaLink="true"`). Changing base later changes every GUID. RSS carries
`dc:creator`, tag + lane categories, `description` (fallback dek);
channel `<link>` is the site/lane page, `atom:link rel="self"` the feed.

## Deploy: GitHub repo + Cloudflare Pages
Publishing is card-free via `tools/publish_gh.sh` (local workspace
tool, not part of the published repo): it syncs the publish set into a
dedicated clone (`publish-repo/`), commits if changed, and pushes to
`github.com/alden-ai-briefs/alden-ai-briefs`; Cloudflare Pages then
builds and deploys. Do not publish by pushing the whole workspace.

Publish set (exactly these, per `tools/publish_gh.sh`):
`README.md`, `wrangler.toml`, `blog/build.py`, `blog/README.md`,
`tools/frontmatter.py`, and `blog/content/`. Everything else in the
local workspace — ledgers, swarm notes, prototypes, redesign
screenshots, sandbox tests, archives — is local-only and must not be
linked to as if it were in the repo. `blog/dist/` is gitignored and
rebuilt on deploy (build command `python3 blog/build.py`, output
`blog/dist`, `BLOG_BASE_URL=https://alden-ai-briefs.pages.dev`).
Repo root is `ai-briefs/` (not `blog/` alone) because `blog/build.py`
imports `../tools/frontmatter.py`.

`wrangler.toml` at repo root pins project name + output dir for local
`wrangler pages deploy blog/dist` / `wrangler pages dev blog/dist`.
Custom domain later: add in Pages settings and rebuild with the new
`BLOG_BASE_URL` (GUIDs change — see above).

## Pipeline (how daily/weekly/monthly tasks add articles)
Gate order is fixed; writing to `content/` before the gates is publishing
before the gate, so it never happens. Each lane task, after research/
synthesis and ledger (`seen.md`) + `memory.md` updates:
1. **Ledger lint:** `python3 ~/workspace/ai-briefs/tools/ledger_lint.py
   <lane seen.md>` (follow its `--help` if the interface differs). Fix
   flagged entries before drafting; do not draft from a failing ledger.
2. **Draft to staging:** write the article to
   `drafts/YYYY-MM-DD-<lane>.md` (weekly: `YYYY-MM-DD-weekly-<lane>.md`,
   monthly: `YYYY-MM-DD-monthly-<lane>.md`) with RSS-ready frontmatter.
   Items come only from that lane's `seen.md` ledger — never invented.
3. **Lint + gates on the draft:** `python3
   ~/workspace/ai-briefs/tools/article_lint.py drafts/<file>` plus the
   blind /100 score bands in ../README.md "Which score gates" (no 80+ bar;
   65-74 publishable, <55 hold). Max 2 revision
   loops. If a lint script is missing/errors, the article stays in
   `drafts/` as held and chat says so — never improvise a substitute lint
   and never move it to `content/` anyway.
4. **Humanizer pass** on the draft (protecting facts, links, numbers,
   verdicts), then **re-lint** (`article_lint.py` again) and spot-check the
   score: the humanizer can reintroduce banned words/length, so a pre-
   humanizer pass alone never ships. Mechanical re-lint failures get fixed
   and re-linted; a blind score in the hold band is held, not shipped.
5. **Promote:** only after lint + gates + re-lint pass, **move** (not copy)
   `drafts/<file>` → `content/<file>`. Still failing after 2 revisions =
   held: draft stays in `drafts/`, chat note says held + score + weakest
   dimension, ledger/memory updates still stand.
6. **Build under the lock** (below), verify the article page and
   `rss.xml` / per-lane feed include it, then the short chat note.
7. Empty/baseline or zero try/watch = no draft, no article, one short chat
   line. Never pad a quiet day/week/month into an article.
8. Commits/pushes via the card-free gh publish route (tools/publish_gh.sh);
   local build only until then.

## Build lock / stagger (shared `dist/`)
All four dailies fire at the same second (weeklies/monthlies likewise, and
8 jobs collide when the 1st is a Sunday), while `build.py` rewrites the
whole shared `dist/` in place. **Never run `build.py` bare from a cron.**
Always build through the lock helper, which queues builders on an
exclusive `flock` (`.build.lock` in this folder) instead of letting them
interleave half-written output:

```sh
python3 ~/workspace/ai-briefs/tools/build_lock.py --lane <lane> -- \
    python3 ~/workspace/ai-briefs/blog/build.py
```

Protocol:
- The lock is advisory — it only protects builders that use the helper.
  Every lane/cadence uses it, every time, including manual rebuilds while
  crons may be running.
- Waiting is normal (default up to 900s): a queued build picks up every
  article already promoted to `content/`, including other lanes'. After
  acquiring, build, then verify your own article is in `dist/` + feeds
  before claiming feeds are current in chat.
- Optional `--stagger <secs>` sleeps before queueing, to spread the
  same-second pile-up; the lock, not the stagger, is the correctness
  mechanism.
- Exit 75 = lock not acquired in time: do not force it and do not delete
  `.build.lock` (deleting a held lock file breaks the queue). Retry the
  build step only, or note in chat that the build is queued behind
  another lane. The lock file remaining on disk afterwards is normal;
  the holder (`lane=… pid=…`) is recorded inside it for debugging.
- A crashed builder releases the lock automatically (flock is held by the
  process), so the queue never wedges on a dead run.

## Scoring
Articles are quality-scored blind on the single /100 rubric in
`../tools/blind-scorer.md` (the /70 scale is retired; do not dual-report).
65–74 is a publishable daily brief; lint is the mechanical gate, the blind
band gates publish-vs-hold (../README.md "Which score gates"). System
health: `python3 ../tools/system_check.py` (read-only).

## Design system — A1 Cover Wall (current, 2026-12-24)

The current system is A1 Cover Wall. Earlier design passes
(light/rice-paper themes, slate/gold lane hues, glass cards, compact
hero) are superseded and are not described here; do not reintroduce
them from old screenshots or notes.

- **Character:** dark-only, cinematic manhwa-volume wall. Original
  CSS/SVG only — no copyrighted artwork, no fake calligraphy.
  Murim/manhwa references (Absolute Regression; The Regressed
  Mercenary's Machinations) inform the ink/rust palette and seal
  motifs, not copied art.
- **Palette:** black void (`--void:#0A0908`), ink/panel browns, bone
  text, dark rust (`--rust:#B23E1E`, text `--rust-tx:#DE9168`) and
  ink red (`--red:#9E2A1B`). All four lane accents and cover palettes
  sit in the black / dark-rust / ink-red family, distinguished by
  shade — Agents ink-red, Extensions oxblood-rust, Design burnt rust,
  Workflow tan-rust — plus seal letter (A/E/D/W) and cover motif.
  No slate or gold lane hues. Bright orange from the first prototype
  stays removed.
- **Hero:** full poster hero (`min-height:100svh`, bottom-anchored)
  on the index; briefs below the fold is intentional. Do not compact
  the hero to pull cards above the fold. Article and lane heroes keep
  their tall poster geometry.
- **Covers:** every article gets a deterministic, slug-seeded SVG
  cover generated at build time (8 compositions × lane palette,
  integrated title lettering, volume number, lane seal) served from
  `/covers/<slug>.svg`, lazy-loaded. `og:image` stays the generated
  PNG because SVG og support is spotty in social scrapers.
- **Logo/seal:** ink-red square seal with cream enso arc,
  mountain-peak stroke and ground slash, in nav and footer; section
  seals reuse the ink-red square. Favicon/OG follow the same mark.
- **Type:** Oswald display (uppercase), Cormorant Garamond italic for
  deks/pull-quotes, system-ui for UI/meta (no embedded Inter), Charter/
  Georgia serif prose. The two display/serif fonts are self-hosted
  woff2 subsets shared across pages, `font-display:swap`.
- **Chrome:** frosted-glass polish on the sticky nav only (blur +
  saturate, sheen, `@supports` and `prefers-reduced-transparency`
  solid fallbacks). No glass cards or panels. Micro-motion only,
  with a reduced-motion fallback; reveal animation never hides
  content if JS fails.
- **Voice:** neutral voice in site chrome and articles, byline
  Alden AI, no personal name anywhere on the site.

## Information architecture

Primary nav: Latest, Tries, Topics, Digests, Archive, Search, RSS.
Lane strip below the masthead carries the four lanes. Tries is
verdict-first and item-level (parsed from verdict lines, verify-checked
against frontmatter try totals), grouped by date, filterable by lane and
cadence. Topics index + per-tag pages; Digests separates weekly/monthly
from dailies; Archive filters by lane/cadence/verdict; Search runs on a
pre-generated search-index.json (titles, deks, tags, headings, pick
names). Filters/search are progressive enhancement via one hashed JS
asset; every page works without JavaScript. Cards carry lane, cadence,
tags and verdict counts.

Performance: clean URLs (no .html redirect tax; RSS GUIDs keep legacy
.html), hashed external CSS cached immutable via `_headers`,
speculation-rules prerender for article links, view transitions, no
external requests.

## Local-only design artifacts (not published)

Prototype sources and redesign evidence live in the local workspace
only; they are **not** in the publish set (see Deploy) and are not in
the published repo, so do not link to them from published pages:

- `prototypes/` — prototype sources (`a-cover-wall`,
  `a1-cover-wall-pure`, `a2-cover-wall-glass`, `a3-cover-wall-scroll`,
  `b-frosted-glass`, `c-ink-scroll`) and `merge-specs/` (the A1
  production spec). Prototype screenshots were deleted in the
  2026-12-24 cleanup; regenerate them with each prototype's shoot
  script if needed.
- `redesign-2026-12-24/` — retained evidence only: `before-*`
  screenshots, the final `pass8-*` screenshot set,
  `pass3-covers-contact-sheet.png`, `pass4-audits/` and
  `skills-guidance.md`. Intermediate pass2–pass7 screenshots were
  deleted in the 2026-12-24 cleanup.
