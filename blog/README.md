# The Agent Brief — static blog + RSS

Blog-level home for four AI-coding brief lanes. GitHub repo `alden-ai-briefs/alden-ai-briefs` +
Cloudflare Pages deploy, live at alden-ai-briefs.pages.dev.

## Layout
- `drafts/*.md` — staging. Articles are written here first and moved to
  `content/` only after every gate passes (see Pipeline below and
  `drafts/README.md`). `build.py` never reads `drafts/`, so a held or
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
  blog-writer skill v2.15.0: `scale` is exactly one of
  `normal|quiet|watch-only|big|weekly|monthly`, chosen by cadence then
  counts (weekly/monthly digests always `weekly`/`monthly`; daily
  watch-only = 0 try and 1+ watch, quiet = 1-2 try/watch with at least
  one try, normal = 3-6 try/watch, big = 7+ try/watch); `window` is
  the inclusive window of data actually checked, `YYYY-MM-DD` or
  `YYYY-MM-DD/YYYY-MM-DD` (real dates, start <= end <= `date`) — the
  coverage checked, not the calendar period or publication date unless
  that is what was checked; `skill_version` is the bare semver in the
  skill's `metadata.version` at drafting (2.15.0 now, no `v` prefix,
  never copied stale from a template), unchanged by a later correction
  unless redrafted under a newer skill. Lint enforces presence (from
  the cutover), the scale enum, window shape/real dates/order and
  skill_version semver shape; scale-vs-counts, window-vs-coverage and
  skill_version-vs-metadata are editorial, checked by hand. Lane keys:
  `claude-code-agents`, `skills-plugins-mcp`, `design-ui-agents`,
  `workflow-optimization`. Writing here *is* publishing.
- `build.py` — Python stdlib-only generator (no installs).
- `dist/` — built site: `index.html` (lane sections), `archive.html`,
  `lanes/<lane>.html`, `articles/<slug>.html`, `rss.xml` (full-text RSS 2.0,
  capped 100 items), `feeds/<lane>.xml` (per-lane, capped 50), `404.html`,
  `.nojekyll`, `sitemap.xml` + `robots.txt` (BASE-relative; 404/feeds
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
Default base is the provisional `https://alden-ai-briefs.pages.dev`;
update it if the real Pages project/custom domain differs, before
sharing feed URLs widely (GUIDs change with base).

## GUID / base URL
Base URL is provisionally `https://alden-ai-briefs.pages.dev` (Cloudflare
Pages project `alden-ai-briefs`). Article URLs are
`<base>/articles/<slug>.html`; RSS GUIDs are those URLs
(`isPermaLink="true"`). If the real project name or a custom domain
differs, rebuild with the correct `BLOG_BASE_URL` *before* sharing feed
URLs widely — changing base later changes every GUID. RSS carries
`dc:creator`, tag + lane categories, `description` (fallback dek);
channel `<link>` is the site/lane page, `atom:link rel="self"` the feed.

## Deploy: GitHub repo + Cloudflare Pages
Repo root is `ai-briefs/` (not `blog/` alone) because `blog/build.py`
imports `../tools/frontmatter.py`. Push to
`github.com/alden-ai-briefs/alden-ai-briefs` (source only; `blog/dist/`
is gitignored and rebuilt on deploy).

Option A — Cloudflare Git integration (simplest, no secrets):
1. Cloudflare dashboard → Workers & Pages → Create → Pages →
   Connect to Git → `alden-ai-briefs/alden-ai-briefs`, project name
   `alden-ai-briefs` (gives `alden-ai-briefs.pages.dev`).
2. Build command: `python3 blog/build.py`
   Build output directory: `blog/dist`
   Environment variable: `BLOG_BASE_URL=https://alden-ai-briefs.pages.dev`
3. Deploy; verify `/`, `/rss.xml`, `/feeds/<lane>.xml` load.

Option B — GitHub Actions (`.github/workflows/cloudflare-pages.yml`,
already in repo): builds then `wrangler pages deploy`. Needs repo
secrets `CLOUDFLARE_API_TOKEN` (Pages edit) + `CLOUDFLARE_ACCOUNT_ID`,
and the Pages project created once in Cloudflare. Use A *or* B, not both
(double deploys).

`wrangler.toml` at repo root pins project name + output dir for local
`wrangler pages deploy blog/dist` / `wrangler pages dev blog/dist`.
Custom domain later: add in Pages settings, rebuild with new
`BLOG_BASE_URL` before sharing feeds.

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

## Design system (2026-12-24 redesign)
Read surface, identity in the frame (Impeccable), type/spacing discipline
(Taste), micro-motion only (Emil): slim sticky masthead, today-first index,
date-grouped card grids (1/2/3/4 columns by width), article TOC rail on
desktop, serif prose at ~66ch, sans frame, lane colour as label text only,
one elevation (border), no gradients/side-tabs/emoji icons. Performance:
clean URLs (no .html redirect tax; RSS GUIDs keep legacy .html), hashed
external CSS cached immutable via `_headers`, speculation-rules prerender
for article links, view transitions, zero webfonts/external requests.
Detector: Impeccable pinned offline = 0 findings; check-ui rendered
412/1024/1440 light+dark = 0 failures.

## Information architecture (2026-12-24 second pass)
Primary nav: Latest, Tries, Topics, Digests, Archive, Search, RSS.
Lane strip below the masthead carries the four lanes. Tries is
verdict-first and item-level (parsed from verdict lines, verify-checked
against frontmatter try totals), grouped by date, filterable by lane and
cadence. Topics index + per-tag pages; Digests separates weekly/monthly
from dailies; Archive filters by lane/cadence/verdict; Search runs on a
pre-generated search-index.json (titles, deks, tags, headings, pick
names). Filters/search are progressive enhancement via one hashed JS
asset; every page works without JavaScript. Cards carry lane, cadence,
tags and verdict counts. No personal name or byline anywhere on the
site; neutral voice in site chrome.

## Art direction (2026-12-24 second pass)

Murim/manhwa-inspired, original CSS/SVG only — no copyrighted artwork,
no fake calligraphy. References: Absolute Regression (near-black,
ice-blue aura, ink splatter, distressed display type) and The Regressed
Mercenary's Machinations (black/white/antique-gold, clock motifs,
metallic title), plus the reader-app layout in reference screenshots
(blurred atmospheric backdrop, cover panel + title/meta, one accent,
chapter-list rows, rounded outline buttons).

Translation: dark mode is near-black ink with a blurred ice/gold/cinnabar
wash behind the hero; light mode is rice paper with fibre texture.
Cinnabar seal-stamp "A" is the logo (masthead + favicon, brush underline).
Serif display type, brush-stroke dividers, per-lane accents
(violet/teal/cinnabar/amber), cover-like lane panels, chapter-row rhythm
on Tries. Every article gets a deterministic SVG cover generated at build
time (slug-seeded ink wash, lane accent, title, seal) at
`/covers/<slug>.svg` (~1.5 KB, lazy-loaded, cached a day); og:image stays
the PNG because SVG og support is spotty in social scrapers. Site chrome
uses neutral voice and carries no personal name.

## Art direction (2026-12-24 third pass)
Whole-site murim ink, not accents: ink-black masthead/hero/lane-hero/
footer in both modes, parchment rice-paper ground with fibre + aura
washes in light, deep ink black in dark, vertical abstract brush-stroke
marginalia (no fake calligraphy), seal stamps, brush-stroke heading
rules, manhwa panel framing (2px ink borders, offset ink shadows).
Logo is an enso ring broken by a sword-slash crossbar over a brush A
(masthead, favicon, cover seal). Covers: 8 compositions (moon/mountains,
wave, sword slash, enso, panel split, gate, rain, brush glyph) x 4
palettes per lane, seeded by slug+lane+verdicts, deterministic SVG
~7 KB avg; contact sheet in redesign-2026-12-24/pass3-covers-contact-sheet.png.
Link soup replaced with pills/chips; lane/topic/digest grids flatten
across days so sparse pages fill the width; hero carries a Worth-trying
rail; lane heroes carry the latest cover. URLs/RSS GUIDs unchanged.

## Art direction (2026-12-24 fourth pass)
Black / dark rust / ink red + Samsung One UI frosted glass, murim ink
motifs retained. Ten-agent component audit in
redesign-2026-12-24/pass4-audits/. Glass: translucent warm layers,
backdrop blur+saturate only on sticky chrome and hero rail (bounded),
translucent fills without blur on cards/rows/prose, rim highlight,
20-24px radii, soft neutral shadows (no offset ink shadows).
Lane accents harmonised inside rust/red family (cinnabar, dark rust,
crimson ink, ember brown); covers recoloured to the same family.
Alignment fixes: card cover edge-to-edge by construction (card padding
0, cover 100% 16/9 — the old bleed was clamped by img max-width,
leaving a 32px white strip), flat grids have no day-head rows (no
stranded single cards), article panel fills the shell with centred
74ch measure, related = 4 filling the row, try thumbs full 16/9 cover
(no cropped lettering), lane panel art uncropped. Detector clean,
check-ui 0 failures, overflow none 412-2560 light+dark.

## Art direction (2026-12-24 eighth pass)
A1 Cover Wall principle applied to every lane: Extensions slate and
Workflow gold removed; all lane accents and cover palettes now sit in
the black / dark-rust / ink-red family, distinguished by shade
(Agents ink-red, Extensions oxblood-rust, Design burnt rust, Workflow
tan-rust) plus seal letter and cover motif. Frost token warmed to
bone-rose; OG lane stripes, chips, banners and styled RSS follow.
